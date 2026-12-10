/* ============================================================================
   canvas_prm.js — Renderizador Científico HTML5 Canvas (HiDPI, Y para cima)
   Fidelidade 1:1 com visualizacao.py (Matplotlib): mesma paleta, eixos 0..100,
   camadas hierárquicas, animações passo a passo e inspeção interativa.
   ============================================================================ */

(function (global) {
  "use strict";

  const PALETA = {
    fundoMapa: "#FFFFFF",
    grade: "#E2E8F0",
    eixo: "#64748B",
    eixoTexto: "#475569",
    obstaculoFill: "rgba(71, 85, 105, 0.86)",
    obstaculoStroke: "#1E293B",
    obstaculoTexto: "#F8FAFC",
    arestaPrm: "rgba(148, 163, 184, 0.58)",
    verticePrm: "#475569",
    visitadoFill: "#F59E0B",
    visitadoStroke: "#92400E",
    ativoHalo: "rgba(37, 99, 235, 0.25)",
    ativoStroke: "#1D4ED8",
    inicioFill: "#15803D",
    objetivoFill: "#DC2626",
    BFS: "#2563EB",
    DFS: "#EA580C",
    Dijkstra: "#16A34A",
    destaqueHover: "#1E293B",
  };

  class PRMCanvasRenderer {
    constructor(canvas, onHoverChange, onSelectChange) {
      this.canvas = canvas;
      this.ctx = canvas.getContext("2d");
      this.onHoverChange = onHoverChange || (() => {});
      this.onSelectChange = onSelectChange || (() => {});

      this.data = null;
      this.vertexMap = new Map();
      this.mode = "comparativo"; // "comparativo" | "BFS" | "DFS" | "Dijkstra" | "PRM"
      this.step = 0;
      this.maxStep = 0;

      this.layers = {
        arestasPrm: true,
        verticesPrm: true,
        visitados: true,
        rotulosObs: true,
        rotulosCaminho: false,
        grade: true,
      };

      this.hoveredId = null;
      this.selectedId = 0;

      // Margens para os eixos métricos (0..100)
      this.pad = { left: 42, right: 16, top: 16, bottom: 38 };
      this.cssSize = 660;

      this._bindPointerEvents();
      this._resizeCanvas();
      window.addEventListener("resize", () => {
        this._resizeCanvas();
        this.render();
      });
    }

    _resizeCanvas() {
      const rect = this.canvas.getBoundingClientRect();
      const size = Math.max(320, Math.round(rect.width || 660));
      const dpr = Math.min(window.devicePixelRatio || 1, 2.5);
      this.cssSize = size;
      this.canvas.width = Math.round(size * dpr);
      this.canvas.height = Math.round(size * dpr);
      this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    setData(payload) {
      this.data = payload;
      this.vertexMap.clear();
      if (payload && payload.grafo && payload.grafo.vertices) {
        for (const v of payload.grafo.vertices) {
          this.vertexMap.set(v.id, v);
        }
      }
      this.selectedId = 0;
      this.hoveredId = null;
      this.recomputeMaxStep(true);
      this._resizeCanvas();
      this.render();
    }

    setMode(mode, jumpToEnd = true) {
      this.mode = mode;
      this.recomputeMaxStep(jumpToEnd);
      this.render();
    }

    setLayers(layers) {
      this.layers = { ...this.layers, ...layers };
      this.render();
    }

    setStep(step) {
      this.step = Math.max(0, Math.min(this.maxStep, Math.round(step)));
      this.render();
    }

    setSelectedVertex(vid) {
      this.selectedId = vid;
      this.render();
    }

    recomputeMaxStep(jumpToEnd = true) {
      if (!this.data) {
        this.maxStep = 0;
        this.step = 0;
        return;
      }
      if (this.mode === "PRM") {
        // Anima vértices (N+2) + arestas (|E|)
        const nv = this.data.grafo.vertices.length;
        const ne = this.data.grafo.arestas.length;
        this.maxStep = nv + ne;
      } else if (this.mode === "comparativo") {
        const b = this.data.buscas;
        const maxVis = Math.max(
          b.BFS.ordem_visita.length,
          b.DFS.ordem_visita.length,
          b.Dijkstra.ordem_visita.length
        );
        // +1 passo final dedicado à exibição completa dos caminhos comparados
        this.maxStep = maxVis + 1;
      } else {
        const res = this.data.buscas[this.mode];
        const nVis = res ? res.ordem_visita.length : 0;
        const nPath = res && res.encontrou_caminho ? Math.max(0, res.caminho.length - 1) : 0;
        this.maxStep = nVis + nPath;
      }

      if (jumpToEnd) {
        this.step = this.maxStep;
      } else {
        this.step = Math.min(this.step, this.maxStep);
      }
    }

    // ---------- Conversão Coordenadas Mundo [0..100] <-> Pixels ----------
    worldToPx(wx, wy) {
      const w = this.data ? this.data.mapa.largura : 100;
      const h = this.data ? this.data.mapa.altura : 100;
      const plotW = this.cssSize - this.pad.left - this.pad.right;
      const plotH = this.cssSize - this.pad.top - this.pad.bottom;
      const side = Math.min(plotW, plotH);
      const offsetX = this.pad.left + (plotW - side) / 2;
      const offsetY = this.pad.top + (plotH - side) / 2;
      const px = offsetX + (wx / w) * side;
      const py = offsetY + side - (wy / h) * side; // Y aponta para CIMA
      return { px, py, side, offsetX, offsetY };
    }

    _plotBox() {
      const plotW = this.cssSize - this.pad.left - this.pad.right;
      const plotH = this.cssSize - this.pad.top - this.pad.bottom;
      const side = Math.min(plotW, plotH);
      const offsetX = this.pad.left + (plotW - side) / 2;
      const offsetY = this.pad.top + (plotH - side) / 2;
      return { offsetX, offsetY, side };
    }

    _bindPointerEvents() {
      const pickVertex = (evt) => {
        if (!this.data) return null;
        const rect = this.canvas.getBoundingClientRect();
        const mx = evt.clientX - rect.left;
        const my = evt.clientY - rect.top;
        let bestId = null;
        let bestDist = 14; // raio de captura em px
        for (const v of this.data.grafo.vertices) {
          const { px, py } = this.worldToPx(v.x, v.y);
          const d = Math.hypot(mx - px, my - py);
          if (d < bestDist) {
            bestDist = d;
            bestId = v.id;
          }
        }
        return bestId;
      };

      this.canvas.addEventListener("mousemove", (evt) => {
        const hit = pickVertex(evt);
        if (hit !== this.hoveredId) {
          this.hoveredId = hit;
          this.canvas.style.cursor = hit !== null ? "pointer" : "crosshair";
          this.onHoverChange(hit);
          this.render();
        }
      });

      this.canvas.addEventListener("mouseleave", () => {
        if (this.hoveredId !== null) {
          this.hoveredId = null;
          this.onHoverChange(null);
          this.render();
        }
      });

      this.canvas.addEventListener("click", (evt) => {
        const hit = pickVertex(evt);
        if (hit !== null) {
          this.selectedId = hit;
          this.onSelectChange(hit);
          this.render();
        }
      });
    }

    // ---------- Renderização Principal em Camadas ----------
    render() {
      const ctx = this.ctx;
      ctx.clearRect(0, 0, this.cssSize, this.cssSize);

      if (!this.data) {
        ctx.fillStyle = "#64748B";
        ctx.font = "600 14px sans-serif";
        ctx.textAlign = "center";
        ctx.fillText("Carregando ambiente 2D...", this.cssSize / 2, this.cssSize / 2);
        return;
      }

      const box = this._plotBox();

      // 1. Fundo da área do mapa [0..100] x [0..100]
      ctx.fillStyle = PALETA.fundoMapa;
      ctx.fillRect(box.offsetX, box.offsetY, box.side, box.side);

      // 2. Grade e eixos métricos
      this._drawGridAndAxes(ctx, box);

      // 3. Obstáculos retangulares (O1..O10)
      this._drawObstacles(ctx);

      // 4. Camada do Grafo / PRM (com suporte à animação PRM)
      if (this.mode === "PRM") {
        this._drawPRMAnimation(ctx);
      } else {
        this._drawFullPRMBackground(ctx);
      }

      // 5. Camada das Buscas (BFS / DFS / Dijkstra / Comparativo)
      if (this.mode === "comparativo") {
        this._drawComparativeSearches(ctx);
      } else if (this.mode === "BFS" || this.mode === "DFS" || this.mode === "Dijkstra") {
        this._drawSingleSearch(ctx, this.mode);
      }

      // 6. Destaque do vértice sob hover ou selecionado
      const focusId = this.hoveredId !== null ? this.hoveredId : this.selectedId;
      if (focusId !== null && this.vertexMap.has(focusId)) {
        this._drawVertexFocus(ctx, focusId);
      }

      // 7. Marcadores S (círculo verde) e G (estrela vermelha) sempre por cima
      this._drawStartAndGoal(ctx);

      // 8. Borda externa limpa da área de plotagem
      ctx.strokeStyle = "#94A3B8";
      ctx.lineWidth = 1.25;
      ctx.strokeRect(box.offsetX, box.offsetY, box.side, box.side);
    }

    _drawGridAndAxes(ctx, box) {
      const w = this.data.mapa.largura;
      const h = this.data.mapa.altura;
      const ticks = [0, 20, 40, 60, 80, 100];

      ctx.save();
      ctx.font = "11px monospace";
      ctx.fillStyle = PALETA.eixoTexto;

      for (const t of ticks) {
        const pX = this.worldToPx(t, 0);
        const pY = this.worldToPx(0, t);

        if (this.layers.grade && t > 0 && t < w) {
          ctx.strokeStyle = PALETA.grade;
          ctx.lineWidth = 1;
          ctx.setLineDash([3, 3]);
          ctx.beginPath();
          ctx.moveTo(pX.px, box.offsetY);
          ctx.lineTo(pX.px, box.offsetY + box.side);
          ctx.stroke();

          ctx.beginPath();
          ctx.moveTo(box.offsetX, pY.py);
          ctx.lineTo(box.offsetX + box.side, pY.py);
          ctx.stroke();
          ctx.setLineDash([]);
        }

        // Labels eixo X
        ctx.textAlign = "center";
        ctx.textBaseline = "top";
        ctx.fillText(String(t), pX.px, box.offsetY + box.side + 6);

        // Labels eixo Y
        ctx.textAlign = "right";
        ctx.textBaseline = "middle";
        ctx.fillText(String(t), box.offsetX - 7, pY.py);
      }

      // Títulos dos eixos
      ctx.font = "600 11.5px sans-serif";
      ctx.fillStyle = PALETA.eixo;
      ctx.textAlign = "center";
      ctx.textBaseline = "bottom";
      ctx.fillText("Coordenada X (unidades)", box.offsetX + box.side / 2, this.cssSize - 3);

      ctx.save();
      ctx.translate(12, box.offsetY + box.side / 2);
      ctx.rotate(-Math.PI / 2);
      ctx.textAlign = "center";
      ctx.textBaseline = "top";
      ctx.fillText("Coordenada Y (unidades)", 0, 0);
      ctx.restore();

      ctx.restore();
    }

    _drawObstacles(ctx) {
      ctx.save();
      for (const obs of this.data.mapa.obstaculos) {
        const pBL = this.worldToPx(obs.x, obs.y);
        const pTR = this.worldToPx(obs.x + obs.largura, obs.y + obs.altura);
        const rx = pBL.px;
        const ry = pTR.py;
        const rw = pTR.px - pBL.px;
        const rh = pBL.py - pTR.py;

        ctx.fillStyle = PALETA.obstaculoFill;
        ctx.fillRect(rx, ry, rw, rh);
        ctx.strokeStyle = PALETA.obstaculoStroke;
        ctx.lineWidth = 1.2;
        ctx.strokeRect(rx, ry, rw, rh);

        if (this.layers.rotulosObs && rw >= 18 && rh >= 14) {
          ctx.fillStyle = PALETA.obstaculoTexto;
          ctx.font = "700 10.5px monospace";
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillText(obs.id, rx + rw / 2, ry + rh / 2);
        }
      }
      ctx.restore();
    }

    _drawFullPRMBackground(ctx) {
      const vertices = this.data.grafo.vertices;
      const arestas = this.data.grafo.arestas;

      if (this.layers.arestasPrm) {
        ctx.save();
        ctx.strokeStyle = PALETA.arestaPrm;
        ctx.lineWidth = 1;
        ctx.beginPath();
        for (const e of arestas) {
          const vu = this.vertexMap.get(e.u);
          const vv = this.vertexMap.get(e.v);
          if (!vu || !vv) continue;
          const pu = this.worldToPx(vu.x, vu.y);
          const pv = this.worldToPx(vv.x, vv.y);
          ctx.moveTo(pu.px, pu.py);
          ctx.lineTo(pv.px, pv.py);
        }
        ctx.stroke();
        ctx.restore();
      }

      if (this.layers.verticesPrm) {
        ctx.save();
        const radius = vertices.length > 250 ? 2.4 : 3.2;
        for (const v of vertices) {
          if (v.tipo !== "amostra") continue;
          const p = this.worldToPx(v.x, v.y);
          ctx.fillStyle = PALETA.verticePrm;
          ctx.beginPath();
          ctx.arc(p.px, p.py, radius, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.restore();
      }
    }

    _drawPRMAnimation(ctx) {
      const vertices = this.data.grafo.vertices;
      const arestas = this.data.grafo.arestas;
      const nv = vertices.length;
      const isFinal = this.step >= this.maxStep;

      const visibleVertices = Math.min(nv, this.step);
      const visibleEdges = Math.max(0, this.step - nv);

      // Arestas construídas até o passo atual
      if (this.layers.arestasPrm && visibleEdges > 0) {
        ctx.save();
        ctx.strokeStyle = PALETA.arestaPrm;
        ctx.lineWidth = 1.1;
        const limitNormal = isFinal ? visibleEdges : visibleEdges - 1;
        ctx.beginPath();
        for (let i = 0; i < limitNormal; i++) {
          const e = arestas[i];
          const pu = this.worldToPx(this.vertexMap.get(e.u).x, this.vertexMap.get(e.u).y);
          const pv = this.worldToPx(this.vertexMap.get(e.v).x, this.vertexMap.get(e.v).y);
          ctx.moveTo(pu.px, pu.py);
          ctx.lineTo(pv.px, pv.py);
        }
        ctx.stroke();

        // Apenas DURANTE a animação destaca a aresta recém-adicionada em grafite
        if (!isFinal) {
          const lastEdge = arestas[visibleEdges - 1];
          if (lastEdge) {
            const pu = this.worldToPx(this.vertexMap.get(lastEdge.u).x, this.vertexMap.get(lastEdge.u).y);
            const pv = this.worldToPx(this.vertexMap.get(lastEdge.v).x, this.vertexMap.get(lastEdge.v).y);
            ctx.strokeStyle = "#1E293B";
            ctx.lineWidth = 2.4;
            ctx.beginPath();
            ctx.moveTo(pu.px, pu.py);
            ctx.lineTo(pv.px, pv.py);
            ctx.stroke();
          }
        }
        ctx.restore();
      }

      // Vértices sorteados até o passo atual
      if (this.layers.verticesPrm) {
        ctx.save();
        const radius = nv > 250 ? 2.6 : 3.4;
        for (let i = 0; i < visibleVertices; i++) {
          const v = vertices[i];
          if (v.tipo !== "amostra") continue;
          const p = this.worldToPx(v.x, v.y);
          const isLatest = !isFinal && this.step <= nv && i === visibleVertices - 1;
          ctx.fillStyle = isLatest ? "#1E293B" : PALETA.verticePrm;
          ctx.beginPath();
          ctx.arc(p.px, p.py, isLatest ? radius + 2.2 : radius, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.restore();
      }
    }

    _drawSingleSearch(ctx, algoName) {
      const res = this.data.buscas[algoName];
      if (!res) return;

      const cor = PALETA[algoName];
      const nVisTotal = res.ordem_visita.length;
      const visitedCount = Math.min(nVisTotal, this.step);
      const visitedSlice = res.ordem_visita.slice(0, visitedCount);
      const visitedSet = new Set(visitedSlice);

      // Arestas exploradas entre vértices já visitados (suave na cor do algoritmo)
      if (this.layers.visitados && visitedCount > 1) {
        ctx.save();
        ctx.strokeStyle = this._hexToRgba(cor, 0.25);
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        for (const e of this.data.grafo.arestas) {
          if (visitedSet.has(e.u) && visitedSet.has(e.v)) {
            const pu = this.worldToPx(this.vertexMap.get(e.u).x, this.vertexMap.get(e.u).y);
            const pv = this.worldToPx(this.vertexMap.get(e.v).x, this.vertexMap.get(e.v).y);
            ctx.moveTo(pu.px, pu.py);
            ctx.lineTo(pv.px, pv.py);
          }
        }
        ctx.stroke();
        ctx.restore();
      }

      // Vértices visitados (âmbar)
      if (this.layers.visitados) {
        ctx.save();
        const radius = this.data.grafo.vertices.length > 250 ? 3.2 : 4.4;
        for (let i = 0; i < visitedSlice.length; i++) {
          const vid = visitedSlice[i];
          const v = this.vertexMap.get(vid);
          if (!v || v.tipo !== "amostra") continue;
          const p = this.worldToPx(v.x, v.y);
          ctx.fillStyle = PALETA.visitadoFill;
          ctx.strokeStyle = PALETA.visitadoStroke;
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.arc(p.px, p.py, radius, 0, Math.PI * 2);
          ctx.fill();
          ctx.stroke();
        }

        // Nó ativo atual durante a animação de exploração
        if (this.step > 0 && this.step <= nVisTotal) {
          const currentId = visitedSlice[visitedSlice.length - 1];
          const cv = this.vertexMap.get(currentId);
          if (cv) {
            const p = this.worldToPx(cv.x, cv.y);
            ctx.fillStyle = this._hexToRgba(cor, 0.28);
            ctx.beginPath();
            ctx.arc(p.px, p.py, 11, 0, Math.PI * 2);
            ctx.fill();

            ctx.fillStyle = cor;
            ctx.strokeStyle = "#FFFFFF";
            ctx.lineWidth = 2;
            ctx.beginPath();
            ctx.arc(p.px, p.py, 6, 0, Math.PI * 2);
            ctx.fill();
            ctx.stroke();
          }
        }
        ctx.restore();
      }

      // Caminho reconstruído (anima aresta a aresta após concluir a visitação)
      if (res.encontrou_caminho && this.step > nVisTotal) {
        const edgesToShow = Math.min(res.arestas_caminho.length, this.step - nVisTotal);
        this._drawPath(ctx, res.arestas_caminho.slice(0, edgesToShow), cor, 3.4, [], this.layers.rotulosCaminho);
      } else if (res.encontrou_caminho && this.step === this.maxStep) {
        this._drawPath(ctx, res.arestas_caminho, cor, 3.4, [], this.layers.rotulosCaminho);
      }
    }

    _drawComparativeSearches(ctx) {
      const b = this.data.buscas;
      const isFinal = this.step >= this.maxStep;

      if (!isFinal) {
        // Animação simultânea dos 3 algoritmos explorando o grafo!
        const algos = ["DFS", "BFS", "Dijkstra"];
        for (const nome of algos) {
          const res = b[nome];
          const count = Math.min(res.ordem_visita.length, this.step);
          if (count <= 0) continue;
          const cor = PALETA[nome];

          if (this.layers.visitados) {
            ctx.save();
            for (let i = 0; i < count; i++) {
              const v = this.vertexMap.get(res.ordem_visita[i]);
              if (!v || v.tipo !== "amostra") continue;
              const p = this.worldToPx(v.x, v.y);
              ctx.fillStyle = this._hexToRgba(cor, 0.25);
              ctx.beginPath();
              ctx.arc(p.px, p.py, 5.2, 0, Math.PI * 2);
              ctx.fill();
            }
            // Frente ativa de cada busca
            const activeV = this.vertexMap.get(res.ordem_visita[count - 1]);
            if (activeV) {
              const p = this.worldToPx(activeV.x, activeV.y);
              ctx.fillStyle = cor;
              ctx.strokeStyle = "#FFFFFF";
              ctx.lineWidth = 1.8;
              ctx.beginPath();
              ctx.arc(p.px, p.py, 6, 0, Math.PI * 2);
              ctx.fill();
              ctx.stroke();
            }
            ctx.restore();
          }

          if (count >= res.ordem_visita.length && res.encontrou_caminho) {
            const width = nome === "DFS" ? 3.4 : nome === "BFS" ? 2.9 : 2.5;
            this._drawPath(ctx, res.arestas_caminho, cor, width, [], false);
          }
        }
        return;
      }

      // Estado final comparativo: linhas sólidas limpas (DFS -> BFS -> Dijkstra)
      if (b.DFS.encontrou_caminho) {
        this._drawPath(ctx, b.DFS.arestas_caminho, PALETA.DFS, 3.4, [], false);
      }
      if (b.BFS.encontrou_caminho) {
        this._drawPath(ctx, b.BFS.arestas_caminho, PALETA.BFS, 2.9, [], false);
      }
      if (b.Dijkstra.encontrou_caminho) {
        this._drawPath(ctx, b.Dijkstra.arestas_caminho, PALETA.Dijkstra, 2.6, [], this.layers.rotulosCaminho);
      }
    }

    _drawPath(ctx, arestasCaminho, color, lineWidth, dash, showLabels) {
      if (!arestasCaminho || arestasCaminho.length === 0) return;
      ctx.save();
      ctx.strokeStyle = color;
      ctx.lineWidth = lineWidth;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      ctx.setLineDash(dash || []);

      ctx.beginPath();
      for (const e of arestasCaminho) {
        const vu = this.vertexMap.get(e.u);
        const vv = this.vertexMap.get(e.v);
        if (!vu || !vv) continue;
        const pu = this.worldToPx(vu.x, vu.y);
        const pv = this.worldToPx(vv.x, vv.y);
        ctx.moveTo(pu.px, pu.py);
        ctx.lineTo(pv.px, pv.py);
      }
      ctx.stroke();
      ctx.setLineDash([]);

      // Nós do caminho
      const pathNodes = new Set();
      for (const e of arestasCaminho) {
        pathNodes.add(e.u);
        pathNodes.add(e.v);
      }
      for (const vid of pathNodes) {
        const v = this.vertexMap.get(vid);
        if (!v || v.tipo !== "amostra") continue;
        const p = this.worldToPx(v.x, v.y);
        ctx.fillStyle = color;
        ctx.strokeStyle = "#FFFFFF";
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.arc(p.px, p.py, 4.4, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
      }

      // Modo Rastreabilidade: IDs dos vértices e pesos de cada aresta com halo branco
      if (showLabels) {
        ctx.font = "700 10.5px monospace";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";

        for (const e of arestasCaminho) {
          const vu = this.vertexMap.get(e.u);
          const vv = this.vertexMap.get(e.v);
          if (!vu || !vv) continue;
          const pu = this.worldToPx(vu.x, vu.y);
          const pv = this.worldToPx(vv.x, vv.y);
          const mx = (pu.px + pv.px) / 2;
          const my = (pu.py + pv.py) / 2;
          this._drawHaloText(ctx, e.peso.toFixed(1), mx, my - 6, color);
        }

        for (const vid of pathNodes) {
          const v = this.vertexMap.get(vid);
          if (!v) continue;
          const p = this.worldToPx(v.x, v.y);
          this._drawHaloText(ctx, `v${vid}`, p.px, p.py - 11, "#0F172A");
        }
      }
      ctx.restore();
    }

    _drawVertexFocus(ctx, vid) {
      const v = this.vertexMap.get(vid);
      if (!v) return;
      const adj = this.data.grafo.lista_adjacencia[String(vid)] || [];
      const p0 = this.worldToPx(v.x, v.y);

      ctx.save();
      // Arestas diretas do vértice inspecionado
      for (const [vizId, peso] of adj) {
        const vv = this.vertexMap.get(vizId);
        if (!vv) continue;
        const p1 = this.worldToPx(vv.x, vv.y);
        ctx.strokeStyle = PALETA.destaqueHover;
        ctx.lineWidth = 2.2;
        ctx.beginPath();
        ctx.moveTo(p0.px, p0.py);
        ctx.lineTo(p1.px, p1.py);
        ctx.stroke();

        // Peso da aresta destacada
        const mx = (p0.px + p1.px) / 2;
        const my = (p0.py + p1.py) / 2;
        ctx.font = "700 10px monospace";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        this._drawHaloText(ctx, peso.toFixed(1), mx, my, "#1E293B");
      }

      // Anel de foco no vértice
      ctx.strokeStyle = PALETA.destaqueHover;
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.arc(p0.px, p0.py, 10, 0, Math.PI * 2);
      ctx.stroke();

      ctx.font = "700 11px monospace";
      ctx.textAlign = "center";
      ctx.textBaseline = "bottom";
      this._drawHaloText(ctx, `v${vid} (${v.x.toFixed(1)}, ${v.y.toFixed(1)})`, p0.px, p0.py - 12, "#0F172A");
      ctx.restore();
    }

    _drawStartAndGoal(ctx) {
      const [sx, sy] = this.data.mapa.inicio;
      const [gx, gy] = this.data.mapa.objetivo;
      const ps = this.worldToPx(sx, sy);
      const pg = this.worldToPx(gx, gy);

      ctx.save();
      // S: Círculo verde com borda branca
      ctx.fillStyle = PALETA.inicioFill;
      ctx.strokeStyle = "#FFFFFF";
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.arc(ps.px, ps.py, 8.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();

      ctx.fillStyle = "#FFFFFF";
      ctx.font = "800 10.5px sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("S", ps.px, ps.py + 0.5);

      // G: Estrela vermelha de 5 pontas com borda branca
      this._drawStar(ctx, pg.px, pg.py, 5, 11.5, 5.2, PALETA.objetivoFill, "#FFFFFF");
      ctx.fillStyle = "#FFFFFF";
      ctx.font = "800 9.5px sans-serif";
      ctx.fillText("G", pg.px, pg.py + 0.5);
      ctx.restore();
    }

    _drawStar(ctx, cx, cy, spikes, outerR, innerR, fill, stroke) {
      let rot = (Math.PI / 2) * 3;
      const step = Math.PI / spikes;
      ctx.beginPath();
      ctx.moveTo(cx, cy - outerR);
      for (let i = 0; i < spikes; i++) {
        ctx.lineTo(cx + Math.cos(rot) * outerR, cy + Math.sin(rot) * outerR);
        rot += step;
        ctx.lineTo(cx + Math.cos(rot) * innerR, cy + Math.sin(rot) * innerR);
        rot += step;
      }
      ctx.closePath();
      ctx.fillStyle = fill;
      ctx.fill();
      ctx.strokeStyle = stroke;
      ctx.lineWidth = 1.8;
      ctx.stroke();
    }

    _drawHaloText(ctx, text, x, y, fill) {
      ctx.strokeStyle = "rgba(255, 255, 255, 0.94)";
      ctx.lineWidth = 3.5;
      ctx.lineJoin = "round";
      ctx.strokeText(text, x, y);
      ctx.fillStyle = fill;
      ctx.fillText(text, x, y);
    }

    _hexToRgba(hex, alpha) {
      const clean = hex.replace("#", "");
      const r = parseInt(clean.slice(0, 2), 16);
      const g = parseInt(clean.slice(2, 4), 16);
      const b = parseInt(clean.slice(4, 6), 16);
      return `rgba(${r}, ${g}, ${b}, ${alpha})`;
    }
  }

  global.PRMCanvasRenderer = PRMCanvasRenderer;
})(window);
