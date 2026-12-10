/* ============================================================================
   app.js — Controlador do Visualizador Científico PRM Pathfinder 2D
   Conecta a UI às rotas reais do servidor Python:
     - GET /api/executar
     - GET /api/experimentos
     - GET /figuras/...
   ============================================================================ */

(function () {
  "use strict";

  const state = {
    scenario: null,
    experiments: null,
    mode: "comparativo",
    isPlaying: false,
    rafId: null,
    lastFrameTs: 0,
    stepAccumulator: 0,
    lockedVertexId: null,
    galleryFilter: "todos",
  };

  // ---------- Referências DOM ----------
  const el = {
    alert: document.getElementById("global-alert"),
    pillSeed: document.getElementById("pill-seed-info"),
    pillGraph: document.getElementById("pill-graph-info"),
    pillAlcancavel: document.getElementById("pill-alcancavel"),

    inpSeed: document.getElementById("inp-seed"),
    valSeed: document.getElementById("val-seed"),
    hintSubseed: document.getElementById("hint-subseed"),

    rngN: document.getElementById("rng-n"),
    inpN: document.getElementById("inp-n"),
    valN: document.getElementById("val-n"),
    selNQuick: document.getElementById("sel-n-quick"),

    rngK: document.getElementById("rng-k"),
    inpK: document.getElementById("inp-k"),
    valK: document.getElementById("val-k"),
    selKQuick: document.getElementById("sel-k-quick"),

    inpObs: document.getElementById("inp-obs"),
    valObs: document.getElementById("val-obs"),
    inpSx: document.getElementById("inp-sx"),
    inpSy: document.getElementById("inp-sy"),
    inpGx: document.getElementById("inp-gx"),
    inpGy: document.getElementById("inp-gy"),
    btnExecutar: document.getElementById("btn-executar"),

    chkArestasPrm: document.getElementById("chk-arestas-prm"),
    chkVerticesPrm: document.getElementById("chk-vertices-prm"),
    chkVisitados: document.getElementById("chk-visitados"),
    chkRotulosObs: document.getElementById("chk-rotulos-obs"),
    chkRotulosCaminho: document.getElementById("chk-rotulos-caminho"),
    chkGrade: document.getElementById("chk-grade"),

    canvas: document.getElementById("prm-canvas"),
    canvasTitle: document.getElementById("canvas-title"),
    canvasSubtitle: document.getElementById("canvas-subtitle"),

    btnAnimPlay: document.getElementById("btn-anim-play"),
    btnAnimReset: document.getElementById("btn-anim-reset"),
    btnAnimPrev: document.getElementById("btn-anim-prev"),
    btnAnimNext: document.getElementById("btn-anim-next"),
    btnAnimEnd: document.getElementById("btn-anim-end"),
    selAnimSpeed: document.getElementById("sel-anim-speed"),
    rngAnimStep: document.getElementById("rng-anim-step"),
    lblAnimStep: document.getElementById("lbl-anim-step"),
    lblAnimStatus: document.getElementById("lbl-anim-status"),

    inspId: document.getElementById("insp-id"),
    inspGrau: document.getElementById("insp-grau"),
    inspCoord: document.getElementById("insp-coord"),
    inspTipo: document.getElementById("insp-tipo"),
    inspNeighbors: document.getElementById("insp-neighbors"),
    btnUnlockVertex: document.getElementById("btn-unlock-vertex"),

    kpiV: document.getElementById("kpi-v"),
    kpiVSub: document.getElementById("kpi-v-sub"),
    kpiE: document.getElementById("kpi-e"),
    kpiESub: document.getElementById("kpi-e-sub"),
    kpiComp: document.getElementById("kpi-comp"),
    kpiCompSub: document.getElementById("kpi-comp-sub"),
    kpiTime: document.getElementById("kpi-time"),
    kpiTimeSub: document.getElementById("kpi-time-sub"),
    kpiCol: document.getElementById("kpi-col"),
    kpiColSub: document.getElementById("kpi-col-sub"),
    kpiOcc: document.getElementById("kpi-occ"),
    kpiOccSub: document.getElementById("kpi-occ-sub"),

    tbodyLiveBuscas: document.getElementById("tbody-live-buscas"),
    inpFilterAdj: document.getElementById("inp-filter-adj"),
    boxAdjList: document.getElementById("box-adj-list"),
    boxPathsTrace: document.getElementById("box-paths-trace"),

    tbodyExp1: document.getElementById("tbody-exp1"),
    tbodyExp2: document.getElementById("tbody-exp2"),
    tbodyExp2Bruto: document.getElementById("tbody-exp2-bruto"),
    wrapExp2Bruto: document.getElementById("wrap-exp2-bruto"),
    btnToggleBruto: document.getElementById("btn-toggle-bruto"),
    tbodyExp3: document.getElementById("tbody-exp3"),
    galleryGrid: document.getElementById("gallery-grid"),

    lightbox: document.getElementById("lightbox"),
    lightboxImg: document.getElementById("lightbox-img"),
    lightboxTitle: document.getElementById("lightbox-title"),
    lightboxClose: document.getElementById("lightbox-close"),
  };

  // ---------- Instância do Renderizador Canvas ----------
  const renderer = new window.PRMCanvasRenderer(
    el.canvas,
    (hoveredId) => {
      if (state.lockedVertexId === null && hoveredId !== null) {
        renderVertexInspector(hoveredId);
      }
    },
    (selectedId) => {
      state.lockedVertexId = selectedId;
      el.btnUnlockVertex.style.display = "inline-flex";
      renderVertexInspector(selectedId);
    }
  );

  // ---------- Utilitários ----------
  function showAlert(msg, kind = "error") {
    el.alert.textContent = msg;
    el.alert.className = `alert-box show ${kind === "warn" ? "alert-warn" : "alert-error"}`;
  }

  function clearAlert() {
    el.alert.className = "alert-box";
    el.alert.textContent = "";
  }

  function fmt(v, digits = 2) {
    if (v === null || v === undefined || Number.isNaN(Number(v))) return "—";
    return Number(v).toFixed(digits);
  }

  function fmtMeanStd(mean, std, digits = 2) {
    if (mean === null || mean === undefined) return "—";
    return `${fmt(mean, digits)} ± ${fmt(std, digits)}`;
  }

  function updateSubseedPreview() {
    const s = parseInt(el.inpSeed.value, 10);
    const valid = Number.isFinite(s) ? s : 102;
    el.valSeed.textContent = String(valid);
    el.hintSubseed.textContent = `Sub-seed PRM automática: ${valid} + 1000 = ${valid + 1000}`;
  }

  // ---------- Chamada ao Backend Python (/api/executar) ----------
  async function executarCenario() {
    stopAnimation();
    clearAlert();
    el.btnExecutar.disabled = true;
    el.btnExecutar.textContent = "Calculando no backend Python...";

    const params = new URLSearchParams({
      seed: el.inpSeed.value,
      amostras: el.inpN.value,
      k: el.inpK.value,
      obstaculos: el.inpObs.value,
      sx: el.inpSx.value,
      sy: el.inpSy.value,
      gx: el.inpGx.value,
      gy: el.inpGy.value,
    });

    try {
      const resp = await fetch(`/api/executar?${params.toString()}`);
      const data = await resp.json();
      if (!resp.ok) {
        throw new Error(data.erro || `Erro HTTP ${resp.status}`);
      }

      state.scenario = data;
      state.lockedVertexId = null;
      el.btnUnlockVertex.style.display = "none";

      renderer.setData(data);
      renderer.setMode(state.mode, true);
      syncAnimationUI();
      renderScenarioMetrics(data);
      renderVertexInspector(0);
      renderTraceability(data);
    } catch (err) {
      showAlert(`Falha ao executar cenário: ${err.message}`, "error");
    } finally {
      el.btnExecutar.disabled = false;
      el.btnExecutar.textContent = "Executar Pipeline Real (Python)";
    }
  }

  // ---------- Atualização dos KPIs e Tabela Ao Vivo ----------
  function renderScenarioMetrics(data) {
    const m = data.mapa;
    const p = data.prm;
    const b = data.buscas;

    el.pillSeed.textContent = `Seed Mapa: ${m.seed} | Sub-seed PRM: ${p.seed_prm}`;
    el.pillGraph.textContent = `|V| = ${p.num_vertices} | |E| = ${p.num_arestas}`;

    el.kpiV.textContent = String(p.num_vertices);
    el.kpiVSub.textContent = `N=${p.num_amostras} + S + G`;

    el.kpiE.textContent = String(p.num_arestas);
    el.kpiESub.textContent = `Grau médio: ${fmt(p.grau_medio, 2)}`;

    el.kpiComp.textContent = String(p.componentes_conexos);
    el.kpiCompSub.textContent = `Densidade: ${fmt(p.densidade, 4)}`;

    el.kpiTime.textContent = `${fmt(p.tempo_construcao_ms, 2)} ms`;
    el.kpiTimeSub.textContent = `Tentativas mapa: ${m.tentativas_geracao}`;

    el.kpiCol.textContent = `${fmt(p.taxa_colisao_pct, 1)}%`;
    el.kpiColSub.textContent = `Rejeitadas: ${p.amostras_rejeitadas} (${fmt(p.taxa_rejeicao_pct, 1)}%)`;

    el.kpiOcc.textContent = `${fmt(m.taxa_ocupacao_pct, 1)}%`;
    el.kpiOccSub.textContent = `Grade válida: ${m.valido_grade ? "Sim" : "Não"}`;

    const encontrou = b.BFS.encontrou_caminho;
    el.pillAlcancavel.textContent = encontrou
      ? "Caminho encontrado entre S e G"
      : `Sem caminho no PRM (${p.componentes_conexos} componentes)`;
    el.pillAlcancavel.style.background = encontrou ? "#dcfce7" : "#fee2e2";
    el.pillAlcancavel.style.color = encontrou ? "#166534" : "#b91c1c";

    const criterios = {
      BFS: "Mínimo de arestas (saltos)",
      DFS: "Primeiro caminho encontrado (profundidade)",
      Dijkstra: "Menor distância euclidiana total (ótimo)",
    };
    const badgeClass = { BFS: "badge-bfs", DFS: "badge-dfs", Dijkstra: "badge-dijk" };

    el.tbodyLiveBuscas.innerHTML = ["BFS", "DFS", "Dijkstra"]
      .map((nome) => {
        const r = b[nome];
        return `
          <tr>
            <td class="text-cell"><span class="badge ${badgeClass[nome]}">${nome}</span></td>
            <td>${r.encontrou_caminho ? '<span class="badge badge-ok">Sim</span>' : '<span class="badge badge-fail">Não</span>'}</td>
            <td class="num">${r.vertices_visitados}</td>
            <td class="num">${r.num_vertices_caminho}</td>
            <td class="num">${r.num_arestas_caminho}</td>
            <td class="num"><strong>${r.distancia_total !== null ? fmt(r.distancia_total, 2) : "—"}</strong></td>
            <td class="num">${fmt(r.tempo_execucao_ms, 4)}</td>
            <td class="text-cell" style="font-weight:400;color:var(--text-secondary);">${criterios[nome]}</td>
          </tr>
        `;
      })
      .join("");

    updateCanvasTitle();
  }

  function updateCanvasTitle() {
    if (!state.scenario) return;
    const m = state.scenario.mapa;
    const p = state.scenario.prm;
    const titles = {
      comparativo: `Ambiente 2D [100×100] — Comparativo BFS × DFS × Dijkstra (seed=${m.seed}, N=${p.num_amostras}, k=${p.k})`,
      BFS: `Busca em Largura (BFS) — seed=${m.seed}, N=${p.num_amostras}, k=${p.k}`,
      DFS: `Busca em Profundidade (DFS) — seed=${m.seed}, N=${p.num_amostras}, k=${p.k}`,
      Dijkstra: `Algoritmo de Dijkstra (Distância Ótima) — seed=${m.seed}, N=${p.num_amostras}, k=${p.k}`,
      PRM: `Construção Passo a Passo do Roadmap Probabilístico (PRM) — seed_prm=${p.seed_prm}`,
    };
    el.canvasTitle.textContent = titles[state.mode] || titles.comparativo;
  }

  // ---------- Inspetor Lateral de Vértice ----------
  function renderVertexInspector(vid) {
    if (!state.scenario) return;
    const v = state.scenario.grafo.vertices.find((item) => item.id === vid);
    if (!v) return;
    const adj = state.scenario.grafo.lista_adjacencia[String(vid)] || [];

    const tipoLabel = v.tipo === "inicio" ? "Início (S)" : v.tipo === "objetivo" ? "Objetivo (G)" : "Amostra Livre";
    el.inspId.textContent = `v${v.id}${v.tipo === "inicio" ? " (S)" : v.tipo === "objetivo" ? " (G)" : ""}`;
    el.inspGrau.textContent = String(v.grau);
    el.inspCoord.textContent = `(${v.x.toFixed(2)}, ${v.y.toFixed(2)})`;
    el.inspTipo.textContent = tipoLabel;

    if (adj.length === 0) {
      el.inspNeighbors.innerHTML = `<li class="neighbor-item"><span>Sem vizinhos (vértice isolado)</span></li>`;
      return;
    }

    el.inspNeighbors.innerHTML = adj
      .map(
        ([vizId, peso]) => `
        <li class="neighbor-item" data-jump-vid="${vizId}" title="Clique para inspecionar v${vizId}">
          <span>v${v.id} → <strong>v${vizId}</strong></span>
          <span>peso = ${Number(peso).toFixed(2)}</span>
        </li>
      `
      )
      .join("");

    el.inspNeighbors.querySelectorAll("[data-jump-vid]").forEach((li) => {
      li.addEventListener("click", () => {
        const target = parseInt(li.dataset.jumpVid, 10);
        state.lockedVertexId = target;
        el.btnUnlockVertex.style.display = "inline-flex";
        renderer.setSelectedVertex(target);
        renderVertexInspector(target);
      });
    });
  }

  // ---------- Aba 2: Lista de Adjacência e Rastreabilidade ----------
  function renderTraceability(data) {
    renderAdjList(data, el.inpFilterAdj.value.trim());

    const badgeClass = { BFS: "badge-bfs", DFS: "badge-dfs", Dijkstra: "badge-dijk" };
    el.boxPathsTrace.innerHTML = ["BFS", "DFS", "Dijkstra"]
      .map((nome) => {
        const r = data.buscas[nome];
        let caminhoHtml = `<p class="card-desc" style="color:var(--color-danger);">Nenhum caminho encontrado entre v0 (S) e v1 (G) neste grafo.</p>`;
        if (r.encontrou_caminho && r.caminho.length > 0) {
          const chips = [];
          for (let i = 0; i < r.caminho.length; i++) {
            const vid = r.caminho[i];
            const tag = vid === 0 ? "v0 (S)" : vid === 1 ? "v1 (G)" : `v${vid}`;
            chips.push(`<span class="chip-node">${tag}</span>`);
            if (i < r.arestas_caminho.length) {
              const peso = r.arestas_caminho[i].peso;
              chips.push(`<span class="chip-edge">—(${peso.toFixed(2)})→</span>`);
            }
          }
          caminhoHtml = `<div class="path-chips">${chips.join("")}</div>`;
        }

        const visitasTexto = r.ordem_visita.map((id) => `v${id}`).join(" → ");
        return `
          <div class="path-card">
            <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;">
              <span class="badge ${badgeClass[nome]}">${nome}</span>
              <span style="font-family:var(--font-mono);font-size:12px;color:var(--text-secondary);">
                Visitados: <strong>${r.vertices_visitados}</strong> |
                Arestas: <strong>${r.num_arestas_caminho}</strong> |
                Distância: <strong>${r.distancia_total !== null ? fmt(r.distancia_total, 2) : "—"}</strong>
              </span>
            </div>
            <div style="margin-top:8px;font-size:11.5px;font-weight:700;color:var(--text-muted);text-transform:uppercase;">
              Caminho Reconstruído (com soma exata dos pesos):
            </div>
            ${caminhoHtml}
            <div style="margin-top:10px;font-size:11.5px;font-weight:700;color:var(--text-muted);text-transform:uppercase;">
              Ordem Completa de Visita (${r.ordem_visita.length} vértices):
            </div>
            <div class="visit-seq">${visitasTexto || "—"}</div>
          </div>
        `;
      })
      .join("");
  }

  function renderAdjList(data, filterText) {
    const adjObj = data.grafo.lista_adjacencia;
    const ids = Object.keys(adjObj)
      .map(Number)
      .sort((a, b) => a - b);

    const lines = [];
    for (const vid of ids) {
      const viz = adjObj[String(vid)] || [];
      const pares = viz.map(([v, p]) => `(${v}, ${Number(p).toFixed(2)})`).join(", ");
      const rawLine = `${vid} -> ${pares || "(isolado)"}`;
      if (filterText && !rawLine.includes(filterText)) continue;
      const role = vid === 0 ? " [S]" : vid === 1 ? " [G]" : "";
      lines.push(
        `<div class="adj-line"><span class="vid-tag">${vid}${role}</span> -&gt; ${pares || "<em>(sem vizinhos)</em>"}</div>`
      );
    }

    el.boxAdjList.innerHTML =
      lines.length > 0 ? lines.join("") : `<div class="adj-line">Nenhum vértice corresponde ao filtro "${filterText}".</div>`;
  }

  // ---------- Controle da Animação ----------
  function syncAnimationUI() {
    el.rngAnimStep.max = String(renderer.maxStep);
    el.rngAnimStep.value = String(renderer.step);
    el.lblAnimStep.textContent = `${renderer.step} / ${renderer.maxStep}`;
    el.btnAnimPlay.textContent = state.isPlaying ? "⏸ Pausar" : "▶ Animar";
    updateAnimationStatusText();
  }

  function updateAnimationStatusText() {
    if (!state.scenario) return;
    const s = renderer.step;
    const max = renderer.maxStep;

    if (state.mode === "PRM") {
      const nv = state.scenario.grafo.vertices.length;
      if (s === 0) {
        el.lblAnimStatus.textContent = "PRM passo 0: mapa pronto com obstáculos. Clique em ▶ Animar para sortear vértices e conectar k-vizinhos.";
      } else if (s <= nv) {
        const v = state.scenario.grafo.vertices[s - 1];
        el.lblAnimStatus.textContent = `Amostragem PRM: inserindo vértice v${v.id} em (${v.x.toFixed(2)}, ${v.y.toFixed(2)}) [${s}/${nv} vértices].`;
      } else {
        const eIdx = s - nv - 1;
        const e = state.scenario.grafo.arestas[eIdx];
        el.lblAnimStatus.textContent = e
          ? `Conexão k-NN livre de colisão: aresta (v${e.u} — v${e.v}), peso = ${e.peso.toFixed(2)} [${eIdx + 1}/${state.scenario.grafo.arestas.length} arestas].`
          : "Roadmap PRM completo.";
      }
      return;
    }

    if (state.mode === "comparativo") {
      if (s >= max) {
        el.lblAnimStatus.textContent =
          "Comparativo completo: Azul = BFS (menor nº de arestas), Laranja = DFS (profundidade), Verde = Dijkstra (menor distância euclidiana).";
      } else if (s === 0) {
        el.lblAnimStatus.textContent = "Passo 0: clique em ▶ Animar para assistir BFS, DFS e Dijkstra explorando o mesmo grafo em paralelo.";
      } else {
        el.lblAnimStatus.textContent = `Exploração simultânea no passo ${s}/${max - 1}: observe BFS abrindo em ondas, DFS mergulhando fundo e Dijkstra guiado pela distância.`;
      }
      return;
    }

    const res = state.scenario.buscas[state.mode];
    const nVis = res.ordem_visita.length;
    if (s === 0) {
      el.lblAnimStatus.textContent = `${state.mode} pronto no vértice inicial v0 (S). Clique em ▶ Animar ou +1 para avançar passo a passo.`;
    } else if (s <= nVis) {
      const vid = res.ordem_visita[s - 1];
      const v = state.scenario.grafo.vertices.find((x) => x.id === vid);
      el.lblAnimStatus.textContent = `${state.mode} visitou o ${s}º vértice: v${vid} em (${v.x.toFixed(1)}, ${v.y.toFixed(1)}). Total visitados até agora: ${s}/${nVis}.`;
    } else {
      const idxAresta = s - nVis - 1;
      const e = res.arestas_caminho[idxAresta];
      el.lblAnimStatus.textContent = e
        ? `${state.mode} reconstruindo caminho final: aresta v${e.u} → v${e.v} (peso ${e.peso.toFixed(2)}). Distância total final: ${fmt(res.distancia_total, 2)}.`
        : `${state.mode} finalizado!`;
    }
  }

  function startAnimation() {
    if (!state.scenario) return;
    if (renderer.step >= renderer.maxStep) {
      renderer.setStep(0);
    }
    state.isPlaying = true;
    state.lastFrameTs = performance.now();
    state.stepAccumulator = 0;
    syncAnimationUI();
    state.rafId = requestAnimationFrame(animationLoop);
  }

  function stopAnimation() {
    state.isPlaying = false;
    if (state.rafId !== null) {
      cancelAnimationFrame(state.rafId);
      state.rafId = null;
    }
    syncAnimationUI();
  }

  function animationLoop(now) {
    if (!state.isPlaying) return;
    const dt = (now - state.lastFrameTs) / 1000;
    state.lastFrameTs = now;
    const speed = Number(el.selAnimSpeed.value) || 15;
    state.stepAccumulator += dt * speed;

    if (state.stepAccumulator >= 1) {
      const advance = Math.floor(state.stepAccumulator);
      state.stepAccumulator -= advance;
      renderer.setStep(renderer.step + advance);
      syncAnimationUI();

      if (renderer.step >= renderer.maxStep) {
        stopAnimation();
        return;
      }
    }
    state.rafId = requestAnimationFrame(animationLoop);
  }

  // ---------- Aba 3: Carregamento de Experimentos Oficiais ----------
  async function carregarExperimentos() {
    try {
      const resp = await fetch("/api/experimentos");
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.erro || `HTTP ${resp.status}`);
      state.experiments = data;
      renderExperimentsTables(data);
      renderGallery(data.figuras, state.galleryFilter);
    } catch (err) {
      el.tbodyExp1.innerHTML = `<tr><td colspan="13">Erro ao carregar experimentos: ${err.message}</td></tr>`;
    }
  }

  function renderExperimentsTables(data) {
    // Exp 1 — Mapa Base seed=102
    el.tbodyExp1.innerHTML = (data.exp1_mapa_base_seed102 || [])
      .map(
        (r) => `
        <tr>
          <td class="num"><strong>${r.N}</strong></td>
          <td class="num">${r.vertices}</td>
          <td class="num">${r.arestas}</td>
          <td class="num">${fmt(r.grau_medio, 2)}</td>
          <td class="num">${r.componentes}</td>
          <td class="num">${fmt(r.taxa_colisao_pct, 2)}%</td>
          <td class="num">${fmt(r.tempo_construcao_ms, 2)}</td>
          <td class="num">${r.visitados_bfs}</td>
          <td class="num">${fmt(r.dist_bfs, 2)}</td>
          <td class="num">${r.visitados_dfs}</td>
          <td class="num">${fmt(r.dist_dfs, 2)}</td>
          <td class="num">${r.visitados_dijkstra}</td>
          <td class="num"><strong>${fmt(r.dist_dijkstra, 2)}</strong></td>
        </tr>
      `
      )
      .join("");

    // Exp 2 — Multi-mapa Média ± DP
    el.tbodyExp2.innerHTML = (data.exp2_multimapa_resumo_N || [])
      .map(
        (r) => `
        <tr>
          <td class="num"><strong>${r.N}</strong></td>
          <td class="num">${r.sucessos}/${r.total_mapas} (${fmt(r.taxa_sucesso_pct, 0)}%)</td>
          <td class="num">${fmtMeanStd(r.arestas, r.arestas_std, 1)}</td>
          <td class="num">${fmtMeanStd(r.componentes, r.componentes_std, 2)}</td>
          <td class="num">${fmtMeanStd(r.taxa_colisao_pct, r.taxa_colisao_pct_std, 2)}%</td>
          <td class="num">${fmtMeanStd(r.tempo_construcao_ms, r.tempo_construcao_ms_std, 2)}</td>
          <td class="num">${fmtMeanStd(r.dist_bfs, r.dist_bfs_std, 2)}</td>
          <td class="num">${fmtMeanStd(r.dist_dfs, r.dist_dfs_std, 2)}</td>
          <td class="num"><strong>${fmtMeanStd(r.dist_dijkstra, r.dist_dijkstra_std, 2)}</strong></td>
        </tr>
      `
      )
      .join("");

    // Exp 2 Bruto — 20 execuções
    el.tbodyExp2Bruto.innerHTML = (data.exp2_multimapa_bruto || [])
      .map((r) => {
        const ok = String(r.encontrou_caminho).toLowerCase() === "true";
        return `
          <tr>
            <td class="num"><strong>${r.seed_mapa}</strong></td>
            <td class="num">${r.N}</td>
            <td class="num">${r.arestas}</td>
            <td class="num">${r.componentes}</td>
            <td>${ok ? '<span class="badge badge-ok">Sim</span>' : '<span class="badge badge-fail">Não</span>'}</td>
            <td class="num">${fmt(r.tempo_construcao_ms, 2)}</td>
            <td class="num">${r.dist_bfs ? fmt(r.dist_bfs, 2) : "—"}</td>
            <td class="num">${r.dist_dfs ? fmt(r.dist_dfs, 2) : "—"}</td>
            <td class="num">${r.dist_dijkstra ? fmt(r.dist_dijkstra, 2) : "—"}</td>
          </tr>
        `;
      })
      .join("");

    // Exp 3 — Sensibilidade a k
    el.tbodyExp3.innerHTML = (data.exp3_multimapa_resumo_k || [])
      .map(
        (r) => `
        <tr>
          <td class="num"><strong>${r.k}</strong></td>
          <td class="num">${r.sucessos}/${r.total_mapas} (${fmt(r.taxa_sucesso_pct, 0)}%)</td>
          <td class="num">${fmtMeanStd(r.arestas, r.arestas_std, 1)}</td>
          <td class="num">${fmtMeanStd(r.grau_medio, r.grau_medio_std, 2)}</td>
          <td class="num">${fmtMeanStd(r.componentes, r.componentes_std, 2)}</td>
          <td class="num">${fmtMeanStd(r.taxa_colisao_pct, r.taxa_colisao_pct_std, 2)}%</td>
          <td class="num">${fmtMeanStd(r.tempo_construcao_ms, r.tempo_construcao_ms_std, 2)}</td>
          <td class="num">${r.dist_bfs !== null ? fmtMeanStd(r.dist_bfs, r.dist_bfs_std, 2) : "—"}</td>
          <td class="num"><strong>${r.dist_dijkstra !== null ? fmtMeanStd(r.dist_dijkstra, r.dist_dijkstra_std, 2) : "—"}</strong></td>
        </tr>
      `
      )
      .join("");
  }

  function renderGallery(figuras, groupFilter) {
    if (!figuras) return;
    const labels = {
      cenario_base: "Cenário Base",
      rastreabilidade: "Rastreabilidade",
      experimentos: "Experimentos",
    };

    const items = [];
    for (const grp of ["cenario_base", "rastreabilidade", "experimentos"]) {
      if (groupFilter !== "todos" && groupFilter !== grp) continue;
      for (const f of figuras[grp] || []) {
        items.push({ ...f, grupo: labels[grp] });
      }
    }

    el.galleryGrid.innerHTML = items
      .map(
        (item) => `
        <article class="figure-card" data-fig-url="${item.url}" data-fig-title="[${item.grupo}] ${item.nome}">
          <img class="figure-thumb" src="${item.url}" alt="${item.nome}" loading="lazy" />
          <div class="figure-caption">[${item.grupo}] ${item.nome}</div>
        </article>
      `
      )
      .join("");

    el.galleryGrid.querySelectorAll(".figure-card").forEach((card) => {
      card.addEventListener("click", () => {
        el.lightboxImg.src = card.dataset.figUrl;
        el.lightboxTitle.textContent = card.dataset.figTitle;
        el.lightbox.classList.add("open");
      });
    });
  }

  // ---------- Eventos da Interface ----------
  function bindEvents() {
    // Abas
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
        document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
        btn.classList.add("active");
        document.getElementById(`tab-${btn.dataset.tab}`).classList.add("active");
        if (btn.dataset.tab === "simulador") {
          renderer.render();
        }
      });
    });

    // Presets
    document.querySelectorAll(".preset-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".preset-btn").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        el.inpSeed.value = btn.dataset.presetSeed;
        el.inpN.value = btn.dataset.presetN;
        el.rngN.value = Math.min(500, Number(btn.dataset.presetN));
        el.valN.textContent = btn.dataset.presetN;
        el.inpK.value = btn.dataset.presetK;
        el.rngK.value = Math.min(25, Number(btn.dataset.presetK));
        el.valK.textContent = btn.dataset.presetK;
        el.inpObs.value = "10";
        el.valObs.textContent = "10";
        el.inpSx.value = "5";
        el.inpSy.value = "5";
        el.inpGx.value = "95";
        el.inpGy.value = "95";
        updateSubseedPreview();
        executarCenario();
      });
    });

    // Sincronização dos inputs numéricos e sliders
    el.inpSeed.addEventListener("input", updateSubseedPreview);

    el.rngN.addEventListener("input", () => {
      el.inpN.value = el.rngN.value;
      el.valN.textContent = el.rngN.value;
    });
    el.inpN.addEventListener("input", () => {
      el.valN.textContent = el.inpN.value;
      el.rngN.value = Math.max(10, Math.min(500, Number(el.inpN.value) || 100));
    });
    el.selNQuick.addEventListener("change", () => {
      if (!el.selNQuick.value) return;
      el.inpN.value = el.selNQuick.value;
      el.rngN.value = el.selNQuick.value;
      el.valN.textContent = el.selNQuick.value;
      el.selNQuick.value = "";
      executarCenario();
    });

    el.rngK.addEventListener("input", () => {
      el.inpK.value = el.rngK.value;
      el.valK.textContent = el.rngK.value;
    });
    el.inpK.addEventListener("input", () => {
      el.valK.textContent = el.inpK.value;
      el.rngK.value = Math.max(1, Math.min(25, Number(el.inpK.value) || 5));
    });
    el.selKQuick.addEventListener("change", () => {
      if (!el.selKQuick.value) return;
      el.inpK.value = el.selKQuick.value;
      el.rngK.value = el.selKQuick.value;
      el.valK.textContent = el.selKQuick.value;
      el.selKQuick.value = "";
      executarCenario();
    });

    el.inpObs.addEventListener("input", () => {
      el.valObs.textContent = el.inpObs.value;
    });

    el.btnExecutar.addEventListener("click", executarCenario);

    // Modos de visualização (Comparativo / BFS / DFS / Dijkstra / PRM)
    document.querySelectorAll(".mode-pill[data-mode]").forEach((btn) => {
      btn.addEventListener("click", () => {
        stopAnimation();
        document.querySelectorAll(".mode-pill[data-mode]").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        state.mode = btn.dataset.mode;
        renderer.setMode(state.mode, true);
        updateCanvasTitle();
        syncAnimationUI();
      });
    });

    // Checkboxes de camadas
    const syncLayers = () => {
      renderer.setLayers({
        arestasPrm: el.chkArestasPrm.checked,
        verticesPrm: el.chkVerticesPrm.checked,
        visitados: el.chkVisitados.checked,
        rotulosObs: el.chkRotulosObs.checked,
        rotulosCaminho: el.chkRotulosCaminho.checked,
        grade: el.chkGrade.checked,
      });
    };
    [
      el.chkArestasPrm,
      el.chkVerticesPrm,
      el.chkVisitados,
      el.chkRotulosObs,
      el.chkRotulosCaminho,
      el.chkGrade,
    ].forEach((chk) => chk.addEventListener("change", syncLayers));

    // Controles da Animação
    el.btnAnimPlay.addEventListener("click", () => {
      if (state.isPlaying) stopAnimation();
      else startAnimation();
    });
    el.btnAnimReset.addEventListener("click", () => {
      stopAnimation();
      renderer.setStep(0);
      syncAnimationUI();
    });
    el.btnAnimPrev.addEventListener("click", () => {
      stopAnimation();
      renderer.setStep(renderer.step - 1);
      syncAnimationUI();
    });
    el.btnAnimNext.addEventListener("click", () => {
      stopAnimation();
      renderer.setStep(renderer.step + 1);
      syncAnimationUI();
    });
    el.btnAnimEnd.addEventListener("click", () => {
      stopAnimation();
      renderer.setStep(renderer.maxStep);
      syncAnimationUI();
    });
    el.rngAnimStep.addEventListener("input", () => {
      stopAnimation();
      renderer.setStep(Number(el.rngAnimStep.value));
      syncAnimationUI();
    });

    // Destravar vértice
    el.btnUnlockVertex.addEventListener("click", () => {
      state.lockedVertexId = null;
      el.btnUnlockVertex.style.display = "none";
      renderer.setSelectedVertex(0);
      renderVertexInspector(0);
    });

    // Filtro da Lista de Adjacência
    el.inpFilterAdj.addEventListener("input", () => {
      if (state.scenario) {
        renderAdjList(state.scenario, el.inpFilterAdj.value.trim());
      }
    });

    // Toggle tabela bruta de 20 execuções
    el.btnToggleBruto.addEventListener("click", () => {
      const open = el.wrapExp2Bruto.style.display === "none";
      el.wrapExp2Bruto.style.display = open ? "block" : "none";
      el.btnToggleBruto.textContent = open ? "Ocultar 20 Execuções Individuais" : "Ver 20 Execuções Individuais";
    });

    // Filtro da galeria de figuras
    document.querySelectorAll("#gallery-filter-bar [data-fig-group]").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll("#gallery-filter-bar [data-fig-group]").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        state.galleryFilter = btn.dataset.figGroup;
        if (state.experiments) {
          renderGallery(state.experiments.figuras, state.galleryFilter);
        }
      });
    });

    // Lightbox
    const closeLightbox = () => el.lightbox.classList.remove("open");
    el.lightboxClose.addEventListener("click", closeLightbox);
    el.lightbox.addEventListener("click", (evt) => {
      if (evt.target === el.lightbox) closeLightbox();
    });
    document.addEventListener("keydown", (evt) => {
      if (evt.key === "Escape") closeLightbox();
    });
  }

  // ---------- Inicialização ----------
  bindEvents();
  updateSubseedPreview();
  executarCenario();
  carregarExperimentos();
})();
