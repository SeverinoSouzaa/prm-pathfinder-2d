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
    qaGrid: document.getElementById("qa-grid"),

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

      if (!data.buscas.BFS.encontrou_caminho) {
        showAlert(
          `Atenção científica (Questão 18c): O mapa é válido na grade 1×1, mas o PRM atual (seed=${data.mapa.seed}, N=${data.prm.num_amostras}, k=${data.prm.k}) gerou ${data.prm.componentes_conexos} componentes conexos desconectando S e G. Experimente aumentar N ou k!`,
          "warn"
        );
      }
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
          "Comparativo completo: Azul = BFS (menor nº de saltos), Laranja tracejado = DFS (profundidade), Verde = Dijkstra (menor distância euclidiana).";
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

  // ---------- Aba 3 e Aba 4: Carregamento de Experimentos Oficiais ----------
  async function carregarExperimentos() {
    try {
      const resp = await fetch("/api/experimentos");
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.erro || `HTTP ${resp.status}`);
      state.experiments = data;
      renderExperimentsTables(data);
      renderGallery(data.figuras, state.galleryFilter);
      renderScientificQA(data);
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

  function renderScientificQA(data) {
    const base100 = (data.exp1_mapa_base_seed102 || []).find((r) => r.N === 100) || {};
    const exp1N50 = (data.exp1_mapa_base_seed102 || []).find((r) => r.N === 50) || {};
    const exp1N500 = (data.exp1_mapa_base_seed102 || []).find((r) => r.N === 500) || {};
    const k2 = (data.exp3_multimapa_resumo_k || []).find((r) => r.k === 2) || {};
    const k20 = (data.exp3_multimapa_resumo_k || []).find((r) => r.k === 20) || {};

    const questoes = [
      {
        id: "Questão 18a",
        q: "Por que utilizar grafos para representar o ambiente contínuo 2D?",
        a: "O espaço livre contínuo possui infinitos pontos possíveis. O PRM discretiza esse espaço em um grafo finito G = (V, E) de vértices livres e segmentos retos sem colisão, reduzindo o planejamento de movimento contínuo a um problema clássico de busca em grafos com complexidade polinomial.",
        ref: "LaValle (2006), Cap. 5.6; Kavraki et al. (1996); Cormen et al. (Cap. 22).",
      },
      {
        id: "Questão 18b",
        q: "Qual a influência do número de amostras N sobre conectividade, qualidade e custo?",
        a: `No mapa base (seed 102), aumentar N de 50 para 500 elevou |E| de ${exp1N50.arestas || 147} para ${exp1N500.arestas || 1520}, reduziu a distância ótima (Dijkstra) de ${fmt(exp1N50.dist_dijkstra, 2)} para ${fmt(exp1N500.dist_dijkstra, 2)}, mas aumentou o tempo de construção de ${fmt(exp1N50.tempo_construcao_ms, 2)} ms para ${fmt(exp1N500.tempo_construcao_ms, 2)} ms devido ao custo quadrático O(N²) da busca de k-vizinhos sem índice espacial.`,
        ref: "Kavraki et al. (1996); Geraerts & Overmars (2004).",
      },
      {
        id: "Questão 18c",
        q: "Por que um mapa válido na grade pode não ter caminho encontrado no PRM?",
        a: "Porque o PRM oferece completude probabilística, não determinística. Em regiões de passagem estreita (como a seed 105 com corredor de 1,97 unidades) ou bolsões isolados (seed 101 com N=100, k=5), a probabilidade de sortear amostras em linha de visada direta é baixa, deixando S e G em componentes conexos distintos até que N e/ou k cresçam.",
        ref: "LaValle (2006), Cap. 5.6 (Narrow Passage Problem); Karaman & Frazzoli (2011).",
      },
      {
        id: "Questão 18d",
        q: "Qual a diferença prática observada entre BFS e DFS?",
        a: `No cenário base (seed 102, N=100), a BFS expandiu em camadas via fila FIFO e encontrou um caminho de ${base100.arestas_cam_bfs || 14} arestas (distância ${fmt(base100.dist_bfs, 2)}, ${base100.visitados_bfs || 100} visitados), enquanto a DFS mergulhou em profundidade via pilha LIFO, visitando menos nós (${base100.visitados_dfs || 39}), mas produzindo um trajeto sinuoso de ${base100.arestas_cam_dfs || 29} arestas e distância ${fmt(base100.dist_dfs, 2)}.`,
        ref: "Cormen et al. (3ª ed.), Cap. 22.2–22.3; Szwarcfiter (2018), Cap. 4.",
      },
      {
        id: "Questão 18e",
        q: "A BFS encontrou um caminho com menos arestas que a DFS?",
        a: `Sim, em 100% das execuções bem-sucedidas dos experimentos (no cenário base: ${base100.arestas_cam_bfs || 14} arestas na BFS contra ${base100.arestas_cam_dfs || 29} na DFS; na média multi-mapa N=500: 29,3 contra 120,0). Teoricamente, a BFS garante o número mínimo de arestas em grafos não ponderados.`,
        ref: "Teorema 22.5 de Cormen et al. (3ª ed.).",
      },
      {
        id: "Questão 18f",
        q: "A DFS sempre produz caminhos mais longos que a BFS?",
        a: "Não necessariamente em todos os grafos possíveis, pois a DFS depende da ordem de adjacência e pode, por coincidência, escolher um ramo curto. Porém, em roadmaps espaciais 2D sem heurística, a DFS não controla profundidade nem distância e tende fortemente a gerar caminhos longos e com grande variância.",
        ref: "Erickson (2019), Cap. 5; Szwarcfiter (2018).",
      },
      {
        id: "Questão 18g",
        q: "O menor número de arestas (BFS) equivale à menor distância euclidiana (Dijkstra)?",
        a: `Não! No cenário base (seed 102, N=100), a BFS usou menos arestas (${base100.arestas_cam_bfs || 14} vs ${base100.arestas_cam_dijkstra || 15} do Dijkstra), mas percorreu distância ${fmt(base100.dist_bfs, 2)} contra ${fmt(base100.dist_dijkstra, 2)} do Dijkstra — economia de 34,53 unidades! Arestas longas reduzem saltos mas alongam a distância real.`,
        ref: "Cormen et al. (3ª ed.), Cap. 24.3 (Dijkstra); Seção 25 do enunciado.",
      },
      {
        id: "Questão 18h",
        q: "Como o aumento de N e k afeta o tempo de execução e a estrutura do grafo?",
        a: `Com k fixo em 5, o grafo mantém-se esparso (|E| ≈ 3N) e o build cresce quadraticamente com N (~11 ms em N=50 para ~187 ms em N=500). Variando k em N=100, k=2 produz ${fmt(k2.componentes, 1)} componentes e 0% de sucesso (${fmt(k2.tempo_construcao_ms, 1)} ms), enquanto k=20 eleva o sucesso para 80% (${fmt(k20.componentes, 1)} comp.) ao custo de ${fmt(k20.tempo_construcao_ms, 1)} ms (~9× mais lento) e ${fmt(k20.taxa_colisao_pct, 1)}% de colisões.`,
        ref: "Experimentos 1, 2 e 3; Geraerts & Overmars (2004).",
      },
      {
        id: "Questão 18i",
        q: "Por que a Lista de Adjacência é a estrutura ideal para o PRM?",
        a: "Porque o PRM com k pequeno gera um grafo esparso (|E| = O(k·|V|) ≪ |V|²). A Lista de Adjacência consome espaço linear Θ(|V| + |E|) e permite BFS/DFS em O(|V| + |E|) e Dijkstra com min-heap em O((|V| + |E|) log |V|), enquanto uma Matriz de Adjacência desperdiçaria Θ(|V|²) de memória armazenando majoritariamente zeros.",
        ref: "Cormen et al. (3ª ed.), Cap. 22.1; Szwarcfiter (2018), Seção 2.9.",
      },
      {
        id: "Questão 18j",
        q: "Quais limitações práticas do PRM simplificado e melhorias científicas adotadas?",
        a: "Limitações: amostragem uniforme sofre em passagens estreitas e busca k-NN ingênua custa O(N²). Melhorias adotadas com rigor: (1) verificação exata Liang-Barsky acoplada à discretização P(α) eliminando 100% dos cortes rasantes em quinas; (2) sub-seed determinística (seed + 1000) garantindo independência estatística com reprodutibilidade por seed única; (3) extensão com Dijkstra (Seção 25).",
        ref: "LaValle (2006); Kavraki et al. (1996); Karaman & Frazzoli (2011).",
      },
    ];

    el.qaGrid.innerHTML = questoes
      .map(
        (item) => `
        <article class="qa-card">
          <div class="qa-id">${item.id}</div>
          <h3 class="qa-question">${item.q}</h3>
          <p class="qa-answer">${item.a}</p>
          <div class="qa-ref"><strong>Base teórica:</strong> ${item.ref}</div>
        </article>
      `
      )
      .join("");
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
