"""Modulo de visualizacao cientifica do ambiente 2D, PRM, buscas e experimentos.

Implementa o modulo de apresentacao grafica utilizando exclusivamente matplotlib
(em conformidade com as Secoes 15 e 21 do TP II), separado da logica algoritmica
de mapa.py, grafo.py, prm.py e buscas.py.

Arquitetura em camadas (zorder):
    1. Grade de fundo e obstaculos retangulares (O1..O10)
    2. Arestas do roadmap PRM
    3. Vertices do PRM e nos visitados pela busca
    4. Caminho encontrado (paleta consistente e acessivel a daltonicos)
    5. Marcadores de inicio S e objetivo G
    6. Rotulos opcionais de rastreabilidade (IDs de vertices e pesos das arestas)

Referencias base:
- Especificacao do TP II de AED II (UFAM/ICET), Secoes 15, 21, 22 e 25.
- Geraerts, R.; Overmars, M. H. (2004). A Comparative Study of PRM Planners.
- Arquitetura em camadas inspirada em python_motion_planning (visualizer_2d.py).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Mapping, Sequence

import matplotlib

if not os.environ.get("DISPLAY") and matplotlib.get_backend().lower() != "agg":
    matplotlib.use("Agg")

import matplotlib.patches as patches
import matplotlib.patheffects as path_effects
import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from buscas import ResultadoBusca
from grafo import Grafo
from mapa import Mapa
from prm import ResultadoPRM

# Paleta cientifica consistente em todo o projeto (acessivel a daltonicos)
CORES_ALGORITMOS: dict[str, str] = {
    "BFS": "#2563EB",       # Azul Royal
    "DFS": "#EA580C",       # Laranja Forte
    "Dijkstra": "#16A34A",  # Verde Esmeralda
}

MARCADORES_ALGORITMOS: dict[str, str] = {
    "BFS": "o",
    "DFS": "s",
    "Dijkstra": "^",
}

ZORDER: dict[str, int] = {
    "grade": 1,
    "obstaculos": 2,
    "rotulos_obstaculos": 3,
    "arestas_prm": 4,
    "vertices_prm": 5,
    "visitados": 6,
    "caminho": 7,
    "vertices_caminho": 8,
    "marcadores_sg": 9,
    "rotulos_caminho": 10,
}


def _salvar_ou_mostrar(
    fig: Figure,
    caminho_arquivo: str | Path | None,
    mostrar: bool,
    dpi: int,
) -> Path | None:
    """Salva a figura em disco (criando diretorios pai) e/ou exibe interativamente."""
    destino: Path | None = None
    if caminho_arquivo is not None:
        destino = Path(caminho_arquivo)
        destino.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(destino, dpi=dpi, bbox_inches="tight", facecolor="white")

    if mostrar:
        plt.show()

    plt.close(fig)
    return destino


def _desenhar_base_mapa(
    ax: Axes,
    mapa: Mapa,
    mostrar_ids_obstaculos: bool = True,
) -> None:
    """Carimbo camada 1: configura eixos 1:1, grade e desenha os obstaculos."""
    ax.set_xlim(0.0, mapa.largura)
    ax.set_ylim(0.0, mapa.altura)
    ax.set_aspect("equal", adjustable="box")
    ax.set_facecolor("#F8FAFC")
    ax.grid(
        True,
        linestyle="--",
        linewidth=0.5,
        alpha=0.45,
        color="#94A3B8",
        zorder=ZORDER["grade"],
    )

    for idx, obs in enumerate(mapa.obstaculos, start=1):
        retangulo = patches.Rectangle(
            (obs.x, obs.y),
            obs.largura,
            obs.altura,
            linewidth=1.1,
            edgecolor="#1E293B",
            facecolor="#475569",
            alpha=0.86,
            zorder=ZORDER["obstaculos"],
        )
        ax.add_patch(retangulo)

        if mostrar_ids_obstaculos:
            ax.text(
                obs.x + obs.largura / 2.0,
                obs.y + obs.altura / 2.0,
                f"O{idx}",
                ha="center",
                va="center",
                fontsize=7.5,
                color="white",
                fontweight="bold",
                zorder=ZORDER["rotulos_obstaculos"],
            )

    ax.set_xlabel("Coordenada X", fontsize=10)
    ax.set_ylabel("Coordenada Y", fontsize=10)


def _desenhar_marcadores_sg(
    ax: Axes,
    mapa: Mapa,
    incluir_coordenadas_legenda: bool = True,
) -> None:
    """Carimbo camada 5: desenha inicio S (circulo verde) e objetivo G (estrela vermelha)."""
    rotulo_s = (
        f"Início S = ({mapa.inicio[0]:.0f}, {mapa.inicio[1]:.0f})"
        if incluir_coordenadas_legenda
        else "Início S"
    )
    rotulo_g = (
        f"Objetivo G = ({mapa.objetivo[0]:.0f}, {mapa.objetivo[1]:.0f})"
        if incluir_coordenadas_legenda
        else "Objetivo G"
    )

    ax.scatter(
        mapa.inicio[0],
        mapa.inicio[1],
        s=130,
        color="#15803D",
        edgecolor="white",
        linewidth=1.5,
        zorder=ZORDER["marcadores_sg"],
        label=rotulo_s,
    )
    ax.scatter(
        mapa.objetivo[0],
        mapa.objetivo[1],
        s=170,
        marker="*",
        color="#DC2626",
        edgecolor="white",
        linewidth=0.8,
        zorder=ZORDER["marcadores_sg"],
        label=rotulo_g,
    )


def _desenhar_roadmap(
    ax: Axes,
    grafo: Grafo,
    id_inicio: int,
    id_objetivo: int,
    cor_arestas: str = "#3B82F6",
    alpha_arestas: float = 0.42,
    largura_arestas: float = 0.75,
    desenhar_vertices: bool = True,
    rotulo_vertices: str | None = None,
) -> None:
    """Carimbo camadas 2 e 3: desenha arestas e vertices do grafo PRM."""
    for u, v, _ in grafo.arestas():
        x1, y1 = grafo.coordenada(u)
        x2, y2 = grafo.coordenada(v)
        ax.plot(
            [x1, x2],
            [y1, y2],
            color=cor_arestas,
            linewidth=largura_arestas,
            alpha=alpha_arestas,
            zorder=ZORDER["arestas_prm"],
        )

    if desenhar_vertices:
        xs: list[float] = []
        ys: list[float] = []
        for vid in grafo.vertices():
            if vid in (id_inicio, id_objetivo):
                continue
            x, y = grafo.coordenada(vid)
            xs.append(x)
            ys.append(y)

        ax.scatter(
            xs,
            ys,
            s=15,
            color="#1D4ED8",
            alpha=0.82,
            zorder=ZORDER["vertices_prm"],
            label=rotulo_vertices,
        )


def _desenhar_caminho(
    ax: Axes,
    grafo: Grafo,
    resultado: ResultadoBusca,
    id_inicio: int,
    id_objetivo: int,
    mostrar_visitados: bool = True,
    mostrar_rotulos_caminho: bool = False,
) -> None:
    """Carimbo camadas 3, 4 e 6: nos visitados, linha do caminho e rotulos opcionais."""
    cor = CORES_ALGORITMOS.get(resultado.algoritmo, "#7C3AED")

    if mostrar_visitados and resultado.ordem_visita:
        vxs: list[float] = []
        vys: list[float] = []
        for vid in resultado.ordem_visita:
            if vid in (id_inicio, id_objetivo):
                continue
            x, y = grafo.coordenada(vid)
            vxs.append(x)
            vys.append(y)

        ax.scatter(
            vxs,
            vys,
            s=22,
            color="#F59E0B",
            alpha=0.68,
            zorder=ZORDER["visitados"],
            label=f"Visitados ({resultado.vertices_visitados})",
        )

    if not resultado.encontrou_caminho or not resultado.caminho:
        return

    coords = [grafo.coordenada(vid) for vid in resultado.caminho]
    px = [c[0] for c in coords]
    py = [c[1] for c in coords]

    ax.plot(
        px,
        py,
        color=cor,
        linewidth=2.8,
        zorder=ZORDER["caminho"],
        label=f"Caminho {resultado.algoritmo}",
    )

    if len(px) > 2:
        ax.scatter(
            px[1:-1],
            py[1:-1],
            s=32,
            color=cor,
            edgecolor="white",
            linewidth=0.8,
            zorder=ZORDER["vertices_caminho"],
        )

    if mostrar_rotulos_caminho:
        halo = [path_effects.withStroke(linewidth=2.6, foreground="white")]

        # ID de cada vertice do caminho (ex.: 0, 17, 53, ..., 1)
        for vid, (x, y) in zip(resultado.caminho, coords):
            ax.annotate(
                f"v{vid}",
                xy=(x, y),
                xytext=(4, 5),
                textcoords="offset points",
                fontsize=7.2,
                fontweight="bold",
                color="#0F172A",
                path_effects=halo,
                zorder=ZORDER["rotulos_caminho"],
            )

        # Peso euclidiano no ponto medio de cada aresta do caminho
        for idx in range(len(resultado.caminho) - 1):
            u = resultado.caminho[idx]
            v = resultado.caminho[idx + 1]
            peso = grafo.peso_aresta(u, v)
            if peso is None:
                continue
            x_med = (coords[idx][0] + coords[idx + 1][0]) / 2.0
            y_med = (coords[idx][1] + coords[idx + 1][1]) / 2.0
            ax.text(
                x_med,
                y_med,
                f"{peso:.1f}",
                ha="center",
                va="center",
                fontsize=6.5,
                color=cor,
                fontweight="bold",
                path_effects=halo,
                zorder=ZORDER["rotulos_caminho"],
            )


def plotar_mapa(
    mapa: Mapa,
    caminho_arquivo: str | Path | None = None,
    mostrar: bool = False,
    mostrar_ids_obstaculos: bool = True,
    dpi: int = 300,
) -> Path | None:
    """Gera e salva a figura oficial do ambiente 2D validado com obstaculos, S e G."""
    fig, ax = plt.subplots(figsize=(7.6, 8.2), dpi=dpi)
    _desenhar_base_mapa(ax, mapa, mostrar_ids_obstaculos=mostrar_ids_obstaculos)
    _desenhar_marcadores_sg(ax, mapa, incluir_coordenadas_legenda=True)

    ocupacao_pct = mapa.taxa_ocupacao_aproximada() * 100.0
    ax.set_title(
        f"Ambiente 2D Validado — seed={mapa.seed} | {len(mapa.obstaculos)} obstáculos "
        f"(ocupação ≈ {ocupacao_pct:.1f}%, tentativas={mapa.tentativas_geracao})",
        fontsize=10.5,
        fontweight="bold",
        pad=34,
    )
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, 1.08),
        ncol=2,
        frameon=True,
        facecolor="white",
        framealpha=0.96,
        fontsize=9,
    )
    fig.tight_layout()
    return _salvar_ou_mostrar(fig, caminho_arquivo, mostrar, dpi)


def plotar_mosaico_mapas(
    mapas: Sequence[Mapa],
    caminho_arquivo: str | Path | None = None,
    mostrar: bool = False,
    dpi: int = 300,
) -> Path | None:
    """Gera um painel horizontal exibindo todos os mapas do protocolo multi-mapa lado a lado."""
    if not mapas:
        raise ValueError("A lista de mapas nao pode estar vazia.")

    n_mapas = len(mapas)
    fig, axes = plt.subplots(1, n_mapas, figsize=(3.9 * n_mapas, 4.7), dpi=dpi)
    if n_mapas == 1:
        axes = [axes]

    for idx, (ax, mapa) in enumerate(zip(axes, mapas)):
        _desenhar_base_mapa(ax, mapa, mostrar_ids_obstaculos=False)
        _desenhar_marcadores_sg(ax, mapa, incluir_coordenadas_legenda=False)
        ocupacao = mapa.taxa_ocupacao_aproximada() * 100.0
        ax.set_title(
            f"seed = {mapa.seed}\nOcupação ≈ {ocupacao:.1f}%",
            fontsize=9.8,
            fontweight="bold",
            pad=8,
        )
        ax.set_xlabel("X", fontsize=9)
        if idx == 0:
            ax.set_ylabel("Y", fontsize=9)
        else:
            ax.set_ylabel("")

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="lower center",
        bbox_to_anchor=(0.5, 0.01),
        ncol=2,
        frameon=True,
        facecolor="white",
        fontsize=9,
    )
    fig.suptitle(
        f"Conjunto Experimental Multi-Mapa ({n_mapas} ambientes validados por grade)",
        fontsize=12.5,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout(rect=(0.0, 0.08, 1.0, 0.91))
    return _salvar_ou_mostrar(fig, caminho_arquivo, mostrar, dpi)


def plotar_prm(
    mapa: Mapa,
    prm: ResultadoPRM,
    caminho_arquivo: str | Path | None = None,
    mostrar: bool = False,
    mostrar_ids_obstaculos: bool = True,
    dpi: int = 300,
) -> Path | None:
    """Gera e salva a figura oficial do Probabilistic Roadmap (PRM) construido."""
    g = prm.grafo
    fig, ax = plt.subplots(figsize=(7.8, 8.4), dpi=dpi)
    _desenhar_base_mapa(ax, mapa, mostrar_ids_obstaculos=mostrar_ids_obstaculos)
    _desenhar_roadmap(
        ax,
        g,
        prm.id_inicio,
        prm.id_objetivo,
        cor_arestas="#3B82F6",
        alpha_arestas=0.45,
        largura_arestas=0.75,
        desenhar_vertices=True,
        rotulo_vertices=f"Amostras livres (N={prm.num_amostras})",
    )
    _desenhar_marcadores_sg(ax, mapa, incluir_coordenadas_legenda=True)

    ax.set_title(
        f"PRM Simplificado — seed={mapa.seed} (sub-seed={prm.seed}) | N={prm.num_amostras}, k={prm.k}\n"
        f"|V|={g.num_vertices} vértices | |E|={g.num_arestas} arestas | Grau médio={g.grau_medio():.2f}",
        fontsize=10.2,
        fontweight="bold",
        pad=34,
    )
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, 1.075),
        ncol=3,
        frameon=True,
        facecolor="white",
        framealpha=0.96,
        fontsize=8.5,
    )
    fig.tight_layout()
    return _salvar_ou_mostrar(fig, caminho_arquivo, mostrar, dpi)


def plotar_busca(
    mapa: Mapa,
    prm: ResultadoPRM,
    resultado: ResultadoBusca,
    caminho_arquivo: str | Path | None = None,
    mostrar: bool = False,
    mostrar_rotulos_caminho: bool = False,
    mostrar_ids_obstaculos: bool = True,
    dpi: int = 300,
) -> Path | None:
    """Gera e salva a figura individual de uma busca (BFS, DFS ou Dijkstra).

    Quando mostrar_rotulos_caminho=True, exibe o ID de cada vertice (v0, v17, ...)
    e o peso euclidiano de cada aresta ao longo do caminho encontrado para
    rastreabilidade direta com a Lista de Adjacencia.
    """
    g = prm.grafo
    fig, ax = plt.subplots(figsize=(7.8, 8.5), dpi=dpi)
    _desenhar_base_mapa(ax, mapa, mostrar_ids_obstaculos=mostrar_ids_obstaculos)
    _desenhar_roadmap(
        ax,
        g,
        prm.id_inicio,
        prm.id_objetivo,
        cor_arestas="#94A3B8",
        alpha_arestas=0.35,
        largura_arestas=0.65,
        desenhar_vertices=False,
    )
    _desenhar_caminho(
        ax,
        g,
        resultado,
        prm.id_inicio,
        prm.id_objetivo,
        mostrar_visitados=True,
        mostrar_rotulos_caminho=mostrar_rotulos_caminho,
    )
    _desenhar_marcadores_sg(ax, mapa, incluir_coordenadas_legenda=False)

    if resultado.encontrou_caminho and resultado.distancia_total is not None:
        subtitulo = (
            f"Visitados: {resultado.vertices_visitados} | "
            f"Caminho: {resultado.num_vertices_caminho} vértices ({resultado.num_arestas_caminho} arestas) | "
            f"Distância: {resultado.distancia_total:.2f} | "
            f"Tempo: {resultado.tempo_execucao * 1000:.3f} ms"
        )
    else:
        subtitulo = (
            f"Caminho NÃO encontrado | Visitados: {resultado.vertices_visitados} | "
            f"Tempo: {resultado.tempo_execucao * 1000:.3f} ms"
        )

    sufixo = " [Rastreabilidade IDs/Pesos]" if mostrar_rotulos_caminho else ""
    ax.set_title(
        f"Busca {resultado.algoritmo}{sufixo} — seed={mapa.seed}, N={prm.num_amostras}, k={prm.k}\n"
        f"{subtitulo}",
        fontsize=9.8,
        fontweight="bold",
        pad=34,
    )
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, 1.075),
        ncol=4,
        frameon=True,
        facecolor="white",
        framealpha=0.96,
        fontsize=8.2,
    )
    fig.tight_layout()
    return _salvar_ou_mostrar(fig, caminho_arquivo, mostrar, dpi)


def plotar_comparativo_buscas(
    mapa: Mapa,
    prm: ResultadoPRM,
    resultados: Mapping[str, ResultadoBusca],
    caminho_arquivo: str | Path | None = None,
    mostrar: bool = False,
    mostrar_rotulos_caminho: bool = False,
    dpi: int = 300,
) -> Path | None:
    """Gera painel 1x3 comparando BFS, DFS e Dijkstra sobre exatamente o mesmo grafo."""
    g = prm.grafo
    nomes = [nome for nome in ("BFS", "DFS", "Dijkstra") if nome in resultados]
    if not nomes:
        raise ValueError("O dicionario de resultados nao contem algoritmos validos.")

    fig, axes = plt.subplots(1, len(nomes), figsize=(6.0 * len(nomes), 6.9), dpi=dpi)
    if len(nomes) == 1:
        axes = [axes]

    for idx, (ax, nome) in enumerate(zip(axes, nomes)):
        res = resultados[nome]
        _desenhar_base_mapa(ax, mapa, mostrar_ids_obstaculos=False)
        _desenhar_roadmap(
            ax,
            g,
            prm.id_inicio,
            prm.id_objetivo,
            cor_arestas="#94A3B8",
            alpha_arestas=0.35,
            largura_arestas=0.6,
            desenhar_vertices=False,
        )
        _desenhar_caminho(
            ax,
            g,
            res,
            prm.id_inicio,
            prm.id_objetivo,
            mostrar_visitados=True,
            mostrar_rotulos_caminho=mostrar_rotulos_caminho,
        )
        _desenhar_marcadores_sg(ax, mapa, incluir_coordenadas_legenda=False)

        if idx > 0:
            ax.set_ylabel("")

        dist_txt = f"{res.distancia_total:.2f}" if res.distancia_total is not None else "N/A"
        ax.set_title(
            f"{nome}\n"
            f"Visitados: {res.vertices_visitados} | Arestas: {res.num_arestas_caminho} | Dist.: {dist_txt}",
            fontsize=10.2,
            fontweight="bold",
            pad=10,
        )
        ax.legend(
            loc="upper center",
            bbox_to_anchor=(0.5, -0.11),
            ncol=2,
            frameon=True,
            facecolor="white",
            framealpha=0.96,
            fontsize=8.3,
        )

    fig.suptitle(
        f"Comparação {' × '.join(nomes)} no Mesmo Grafo PRM "
        f"(seed={mapa.seed}, N={prm.num_amostras}, k={prm.k}, |V|={g.num_vertices}, |E|={g.num_arestas})",
        fontsize=12.5,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout(rect=(0.0, 0.02, 1.0, 0.92))
    return _salvar_ou_mostrar(fig, caminho_arquivo, mostrar, dpi)


def plotar_escalabilidade_n(
    resumo_n: Sequence[Mapping[str, Any]],
    caminho_arquivo: str | Path | None = None,
    mostrar: bool = False,
    titulo_extra: str = "",
    dpi: int = 300,
) -> Path | None:
    """Gera painel cientifico 2x2 de escalabilidade variando N (50, 100, 200, 500).

    Aceita tanto dados de um unico mapa quanto agregados multi-mapa
    (usando chaves *_std opcionais para desenhar barras de erro).
    """
    if not resumo_n:
        raise ValueError("A lista resumo_n nao pode estar vazia.")

    ns = [int(item["N"]) for item in resumo_n]
    fig, axes = plt.subplots(2, 2, figsize=(13.2, 10.2), dpi=dpi)

    def _extrair(chave: str) -> tuple[list[float], list[float] | None]:
        valores = [float(item[chave]) if item.get(chave) is not None else float("nan") for item in resumo_n]
        chave_std = f"{chave}_std"
        if all(chave_std in item and item[chave_std] is not None for item in resumo_n):
            stds = [float(item[chave_std]) for item in resumo_n]
            return valores, stds
        return valores, None

    # (a) Numero de arestas |E| vs N
    ax = axes[0, 0]
    arestas, arestas_std = _extrair("arestas")
    ax.errorbar(
        ns,
        arestas,
        yerr=arestas_std,
        marker="o",
        linewidth=2.2,
        capsize=4,
        color="#1D4ED8",
    )
    ax.set_title("(a) Crescimento do Número de Arestas |E|", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Número de Amostras (N)")
    ax.set_ylabel("Arestas |E|")
    ax.set_xticks(ns)
    ax.grid(True, linestyle="--", alpha=0.45)

    # (b) Tempo de construcao do PRM vs N
    ax = axes[0, 1]
    tempo_prm, tempo_prm_std = _extrair("tempo_construcao_ms")
    ax.errorbar(
        ns,
        tempo_prm,
        yerr=tempo_prm_std,
        marker="D",
        linewidth=2.2,
        capsize=4,
        color="#7C3AED",
    )
    ax.set_title("(b) Tempo de Construção do PRM", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Número de Amostras (N)")
    ax.set_ylabel("Tempo (ms)")
    ax.set_xticks(ns)
    ax.grid(True, linestyle="--", alpha=0.45)

    # (c) Distancia geometrica total: BFS x DFS x Dijkstra
    ax = axes[1, 0]
    for alg, chave in (("BFS", "dist_bfs"), ("DFS", "dist_dfs"), ("Dijkstra", "dist_dijkstra")):
        if chave not in resumo_n[0]:
            continue
        vals, stds = _extrair(chave)
        ax.errorbar(
            ns,
            vals,
            yerr=stds,
            marker=MARCADORES_ALGORITMOS[alg],
            linewidth=2.2,
            capsize=4,
            color=CORES_ALGORITMOS[alg],
            label=alg,
        )
    ax.set_title("(c) Distância Geométrica Total do Caminho", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Número de Amostras (N)")
    ax.set_ylabel("Distância Euclidiana Total")
    ax.set_xticks(ns)
    ax.grid(True, linestyle="--", alpha=0.45)
    ax.legend(frameon=True, facecolor="white")

    # (d) Numero de arestas no caminho: BFS x DFS x Dijkstra
    ax = axes[1, 1]
    for alg, chave in (("BFS", "arestas_cam_bfs"), ("DFS", "arestas_cam_dfs"), ("Dijkstra", "arestas_cam_dijkstra")):
        if chave not in resumo_n[0]:
            continue
        vals, stds = _extrair(chave)
        ax.errorbar(
            ns,
            vals,
            yerr=stds,
            marker=MARCADORES_ALGORITMOS[alg],
            linewidth=2.2,
            capsize=4,
            color=CORES_ALGORITMOS[alg],
            label=alg,
        )
    ax.set_title("(d) Número de Arestas no Caminho Encontrado", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Número de Amostras (N)")
    ax.set_ylabel("Quantidade de Arestas (Saltos)")
    ax.set_xticks(ns)
    ax.grid(True, linestyle="--", alpha=0.45)
    ax.legend(frameon=True, facecolor="white")

    sufixo = f" — {titulo_extra}" if titulo_extra else ""
    fig.suptitle(
        f"Análise de Escalabilidade do PRM em Função de N{sufixo}",
        fontsize=13,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.94))
    return _salvar_ou_mostrar(fig, caminho_arquivo, mostrar, dpi)


def plotar_sensibilidade_k(
    resumo_k: Sequence[Mapping[str, Any]],
    caminho_arquivo: str | Path | None = None,
    mostrar: bool = False,
    titulo_extra: str = "",
    dpi: int = 300,
) -> Path | None:
    """Gera painel cientifico 1x3 de sensibilidade ao parametro k (vizinhos mais proximos)."""
    if not resumo_k:
        raise ValueError("A lista resumo_k nao pode estar vazia.")

    ks = [int(item["k"]) for item in resumo_k]
    fig, axes = plt.subplots(1, 3, figsize=(16.2, 5.4), dpi=dpi)

    def _extrair(chave: str) -> tuple[list[float], list[float] | None]:
        valores = [float(item[chave]) for item in resumo_k]
        chave_std = f"{chave}_std"
        if all(chave_std in item and item[chave_std] is not None for item in resumo_k):
            stds = [float(item[chave_std]) for item in resumo_k]
            return valores, stds
        return valores, None

    # (a) Conectividade: Taxa de sucesso (%) e Componentes conexos
    ax = axes[0]
    sucesso, _ = _extrair("taxa_sucesso_pct")
    cor_suc = "#16A34A"
    linha1 = ax.plot(ks, sucesso, marker="o", linewidth=2.3, color=cor_suc, label="Taxa de sucesso (%)")
    ax.set_ylim(-5, 108)
    ax.set_xlabel("Número de Vizinhos (k)")
    ax.set_ylabel("Taxa de Sucesso (%)", color=cor_suc)
    ax.tick_params(axis="y", labelcolor=cor_suc)
    ax.set_xticks(ks)
    ax.grid(True, linestyle="--", alpha=0.45)

    ax_dir = ax.twinx()
    comps, comps_std = _extrair("componentes")
    cor_comp = "#DC2626"
    linha2 = ax_dir.errorbar(
        ks,
        comps,
        yerr=comps_std,
        marker="s",
        linestyle="--",
        linewidth=2.0,
        capsize=4,
        color=cor_comp,
        label="Componentes conexos",
    )
    ax_dir.set_ylabel("Componentes Conexos", color=cor_comp)
    ax_dir.tick_params(axis="y", labelcolor=cor_comp)
    ax.set_title("(a) Conectividade e Taxa de Sucesso", fontsize=10.5, fontweight="bold")
    handles = [linha1[0], linha2]
    labels = [h.get_label() for h in handles]
    ax.legend(handles, labels, loc="center right", frameon=True, facecolor="white", fontsize=8.3)

    # (b) Grau medio e numero de arestas
    ax = axes[1]
    grau, grau_std = _extrair("grau_medio")
    ax.errorbar(ks, grau, yerr=grau_std, marker="o", linewidth=2.2, capsize=4, color="#2563EB")
    ax.set_title("(b) Grau Médio dos Vértices (2|E|/|V|)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Número de Vizinhos (k)")
    ax.set_ylabel("Grau Médio")
    ax.set_xticks(ks)
    ax.grid(True, linestyle="--", alpha=0.45)

    # (c) Custo computacional: Tempo de construcao do PRM
    ax = axes[2]
    tempo, tempo_std = _extrair("tempo_construcao_ms")
    ax.errorbar(ks, tempo, yerr=tempo_std, marker="D", linewidth=2.2, capsize=4, color="#7C3AED")
    ax.set_title("(c) Tempo de Construção do PRM", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Número de Vizinhos (k)")
    ax.set_ylabel("Tempo (ms)")
    ax.set_xticks(ks)
    ax.grid(True, linestyle="--", alpha=0.45)

    sufixo = f" — {titulo_extra}" if titulo_extra else ""
    fig.suptitle(
        f"Análise de Sensibilidade do Parâmetro k{sufixo}",
        fontsize=13,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.91))
    return _salvar_ou_mostrar(fig, caminho_arquivo, mostrar, dpi)
