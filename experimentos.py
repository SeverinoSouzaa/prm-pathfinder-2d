"""Modulo de experimentos cientificos, coleta de metricas e exportacao reprodutivel.

Executa tres experimentos controlados e reprodutiveis:
    1. Experimento 1 (Mapa Base Oficial — seed=102, k=5, N in {50, 100, 200, 500}):
       atende diretamente a tabela da Secao 17 e as figuras da Secao 22.
    2. Experimento 2 (Generalizacao Multi-Mapa — 5 mapas: seeds 101..105, k=5,
       N in {50, 100, 200, 500}): reporta taxa de sucesso e media +/- desvio padrao.
    3. Experimento 3 (Sensibilidade ao parametro k — 5 mapas: seeds 101..105,
       N=100, k in {2, 3, 5, 10, 20}): avalia conectividade, componentes conexos,
       grau medio e custo computacional (Questoes 18h, 18i e 18j).

Exporta automaticamente dados brutos (.csv/.json), tabelas formatadas (.md/.tex)
e figuras cientificas organizadas em resultados/.

Referencias base:
- Especificacao do TP II de AED II (UFAM/ICET), Secoes 14, 16, 17, 18, 22 e 25.
- Geraerts, R.; Overmars, M. H. (2004). A Comparative Study of PRM Planners.
- Karaman, S.; Frazzoli, E. (2011). Sampling-based Algorithms for Optimal Motion Planning.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
import statistics
from typing import Any, Mapping, Sequence

from buscas import contar_componentes_conexos, executar_todas_buscas
from mapa import Mapa, gerar_mapa
from prm import ID_INICIO, ID_OBJETIVO, construir_prm
from visualizacao import (
    plotar_busca,
    plotar_comparativo_buscas,
    plotar_escalabilidade_n,
    plotar_mapa,
    plotar_mosaico_mapas,
    plotar_painel_prm_e_buscas_mapa,
    plotar_prm,
    plotar_sensibilidade_k,
)

SEED_BASE: int = 102
SEEDS_MULTIMAPA: tuple[int, ...] = (101, 102, 103, 104, 105)
VALORES_N: tuple[int, ...] = (50, 100, 200, 500)
VALORES_K: tuple[int, ...] = (2, 3, 5, 10, 20)
N_PADRAO: int = 100
K_PADRAO: int = 5


def _media_e_desvio(valores: Sequence[float | int | None]) -> tuple[float | None, float | None]:
    """Calcula (media, desvio_padrao) ignorando entradas None."""
    validos = [float(v) for v in valores if v is not None]
    if not validos:
        return None, None
    media = statistics.mean(validos)
    desvio = statistics.stdev(validos) if len(validos) > 1 else 0.0
    return round(media, 4), round(desvio, 4)


def executar_cenario(
    mapa: Mapa,
    num_amostras: int,
    k: int,
    seed_prm: int | None = None,
) -> dict[str, Any]:
    """Executa PRM + BFS + DFS + Dijkstra sobre o mesmo mapa e coleta todas as metricas."""
    prm = construir_prm(mapa, num_amostras=num_amostras, k=k, seed=seed_prm)
    grafo = prm.grafo
    resultados = executar_todas_buscas(grafo, ID_INICIO, ID_OBJETIVO)
    componentes = contar_componentes_conexos(grafo)

    bfs = resultados["BFS"]
    dfs = resultados["DFS"]
    dijk = resultados["Dijkstra"]

    return {
        "seed_mapa": mapa.seed,
        "seed_prm": prm.seed,
        "tentativas_mapa": mapa.tentativas_geracao,
        "N": num_amostras,
        "k": k,
        "vertices": grafo.num_vertices,
        "arestas": grafo.num_arestas,
        "grau_medio": round(grafo.grau_medio(), 4),
        "densidade": round(grafo.densidade(), 6),
        "componentes": componentes,
        "amostras_rejeitadas": prm.amostras_rejeitadas,
        "taxa_colisao_pct": round(prm.taxa_colisao_arestas * 100.0, 2),
        "tempo_construcao_ms": round(prm.tempo_construcao * 1000.0, 4),
        "encontrou_caminho": bfs.encontrou_caminho,
        # BFS
        "visitados_bfs": bfs.vertices_visitados,
        "vertices_cam_bfs": bfs.num_vertices_caminho,
        "arestas_cam_bfs": bfs.num_arestas_caminho if bfs.encontrou_caminho else None,
        "dist_bfs": round(bfs.distancia_total, 4) if bfs.distancia_total is not None else None,
        "tempo_bfs_ms": round(bfs.tempo_execucao * 1000.0, 4),
        # DFS
        "visitados_dfs": dfs.vertices_visitados,
        "vertices_cam_dfs": dfs.num_vertices_caminho,
        "arestas_cam_dfs": dfs.num_arestas_caminho if dfs.encontrou_caminho else None,
        "dist_dfs": round(dfs.distancia_total, 4) if dfs.distancia_total is not None else None,
        "tempo_dfs_ms": round(dfs.tempo_execucao * 1000.0, 4),
        # Dijkstra (Desafio Opcional — Secao 25)
        "visitados_dijkstra": dijk.vertices_visitados,
        "vertices_cam_dijkstra": dijk.num_vertices_caminho,
        "arestas_cam_dijkstra": dijk.num_arestas_caminho if dijk.encontrou_caminho else None,
        "dist_dijkstra": round(dijk.distancia_total, 4) if dijk.distancia_total is not None else None,
        "tempo_dijkstra_ms": round(dijk.tempo_execucao * 1000.0, 4),
    }


def experimento_mapa_base(
    seed: int = SEED_BASE,
    valores_n: Sequence[int] = VALORES_N,
    k: int = K_PADRAO,
) -> list[dict[str, Any]]:
    """Experimento 1: variacao de N sobre o mapa oficial base (Secoes 16 e 17)."""
    mapa = gerar_mapa(seed=seed)
    return [executar_cenario(mapa, num_amostras=n, k=k) for n in valores_n]


def _agregar_grupo(
    chave_agrupamento: str,
    valor_chave: int,
    linhas: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Agrega metricas de um grupo multi-mapa em taxa de sucesso e media +/- desvio padrao."""
    total = len(linhas)
    resolvidos = [r for r in linhas if r["encontrou_caminho"]]
    sucessos = len(resolvidos)

    agregado: dict[str, Any] = {
        chave_agrupamento: valor_chave,
        "total_mapas": total,
        "sucessos": sucessos,
        "taxa_sucesso_pct": round((sucessos / total) * 100.0, 1) if total > 0 else 0.0,
    }

    # Metricas estruturais do grafo/PRM (sempre validas em todos os mapas)
    metricas_grafo = (
        "vertices",
        "arestas",
        "grau_medio",
        "componentes",
        "taxa_colisao_pct",
        "tempo_construcao_ms",
        "visitados_bfs",
        "visitados_dfs",
        "visitados_dijkstra",
        "tempo_bfs_ms",
        "tempo_dfs_ms",
        "tempo_dijkstra_ms",
    )
    for metrica in metricas_grafo:
        media, desvio = _media_e_desvio([r[metrica] for r in linhas])
        agregado[metrica] = media
        agregado[f"{metrica}_std"] = desvio

    # Metricas de caminho (calculadas exclusivamente sobre os mapas com caminho encontrado)
    metricas_caminho = (
        "arestas_cam_bfs",
        "arestas_cam_dfs",
        "arestas_cam_dijkstra",
        "dist_bfs",
        "dist_dfs",
        "dist_dijkstra",
    )
    for metrica in metricas_caminho:
        media, desvio = _media_e_desvio([r[metrica] for r in resolvidos])
        agregado[metrica] = media
        agregado[f"{metrica}_std"] = desvio

    return agregado


def experimento_multimapa_n(
    seeds: Sequence[int] = SEEDS_MULTIMAPA,
    valores_n: Sequence[int] = VALORES_N,
    k: int = K_PADRAO,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Experimento 2: escalabilidade em N avaliada em multiplos mapas (media +/- desvio)."""
    mapas = [gerar_mapa(seed=s) for s in seeds]
    bruto: list[dict[str, Any]] = []
    resumo: list[dict[str, Any]] = []

    for n in valores_n:
        linhas_n = [executar_cenario(mapa, num_amostras=n, k=k) for mapa in mapas]
        bruto.extend(linhas_n)
        resumo.append(_agregar_grupo("N", n, linhas_n))

    return bruto, resumo


def experimento_sensibilidade_k(
    seeds: Sequence[int] = SEEDS_MULTIMAPA,
    num_amostras: int = N_PADRAO,
    valores_k: Sequence[int] = VALORES_K,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Experimento 3: sensibilidade do parametro k em multiplos mapas (Questoes 18h-18j)."""
    mapas = [gerar_mapa(seed=s) for s in seeds]
    bruto: list[dict[str, Any]] = []
    resumo: list[dict[str, Any]] = []

    for k in valores_k:
        linhas_k = [executar_cenario(mapa, num_amostras=num_amostras, k=k) for mapa in mapas]
        bruto.extend(linhas_k)
        resumo.append(_agregar_grupo("k", k, linhas_k))

    return bruto, resumo


def salvar_csv(registros: Sequence[Mapping[str, Any]], caminho: str | Path) -> Path:
    """Exporta uma lista de dicionarios para arquivo CSV UTF-8."""
    destino = Path(caminho)
    destino.parent.mkdir(parents=True, exist_ok=True)
    if not registros:
        destino.write_text("", encoding="utf-8")
        return destino

    colunas = list(registros[0].keys())
    with destino.open("w", newline="", encoding="utf-8") as arq:
        escritor = csv.DictWriter(arq, fieldnames=colunas)
        escritor.writeheader()
        escritor.writerows(registros)
    return destino


def salvar_json(dados: Any, caminho: str | Path) -> Path:
    """Exporta estrutura de resultados para arquivo JSON indentado."""
    destino = Path(caminho)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(
        json.dumps(dados, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return destino


def _fmt(valor: Any, casas: int = 2) -> str:
    """Formata numeros com casas decimais fixas ou traco quando None."""
    if valor is None:
        return "—"
    if isinstance(valor, bool):
        return "Sim" if valor else "Não"
    if isinstance(valor, int):
        return str(valor)
    return f"{float(valor):.{casas}f}"


def _fmt_pm(media: Any, desvio: Any, casas: int = 2, latex: bool = False) -> str:
    """Formata 'media +/- desvio' para Markdown ou LaTeX."""
    if media is None:
        return "—"
    sep = r" $\pm$ " if latex else " ± "
    if desvio is None:
        return f"{float(media):.{casas}f}"
    return f"{float(media):.{casas}f}{sep}{float(desvio):.{casas}f}"


def _alinhar_tabela_markdown(
    cabecalhos: Sequence[str],
    linhas: Sequence[Sequence[str]],
    alinhamentos: Sequence[str] | None = None,
) -> str:
    """Formata uma tabela Markdown com colunas alinhadas em largura fixa (legivel ate em texto puro)."""
    # Remove barras verticais literais dentro de celulas para nunca quebrar o parser Markdown
    cab_limpo = [c.replace("|", "/") for c in cabecalhos]
    linhas_limpas = [[str(cel).replace("|", "/") for cel in linha] for linha in linhas]

    larguras = [len(c) for c in cab_limpo]
    for linha in linhas_limpas:
        for i, cel in enumerate(linha):
            larguras[i] = max(larguras[i], len(cel))

    def _pad(texto: str, largura: int, alin: str) -> str:
        if alin == "r":
            return texto.rjust(largura)
        if alin == "c":
            return texto.center(largura)
        return texto.ljust(largura)

    alins = list(alinhamentos) if alinhamentos else ["l"] * len(cab_limpo)

    out = [
        "| " + " | ".join(_pad(c, larguras[i], alins[i]) for i, c in enumerate(cab_limpo)) + " |"
    ]
    separadores = []
    for i, larg in enumerate(larguras):
        tracos = "-" * max(3, larg)
        if alins[i] == "r":
            separadores.append(tracos[:-1] + ":")
        elif alins[i] == "c":
            separadores.append(":" + tracos[1:-1] + ":")
        else:
            separadores.append(tracos)
    out.append("| " + " | ".join(separadores) + " |")

    for linha in linhas_limpas:
        out.append(
            "| " + " | ".join(_pad(cel, larguras[i], alins[i]) for i, cel in enumerate(linha)) + " |"
        )
    return "\n".join(out)


def _montar_tabela_latex(
    cabecalhos: Sequence[str],
    linhas_tex: Sequence[Sequence[str]],
    legenda_tex: str,
    label_tex: str,
    alinhamento_tex: str,
) -> str:
    """Gera bloco LaTeX booktabs pronto para inclusao direta via \\input."""
    cab_tex = [c.replace("%", r"\%") for c in cabecalhos]
    tex_linhas = [
        r"\begin{table}[htbp]",
        r"\centering",
        rf"\caption{{{legenda_tex}}}",
        rf"\label{{{label_tex}}}",
        r"\resizebox{\textwidth}{!}{%",
        rf"\begin{{tabular}}{{{alinhamento_tex}}}",
        r"\toprule",
        " & ".join(cab_tex) + r" \\",
        r"\midrule",
    ]
    for linha in linhas_tex:
        tex_linhas.append(" & ".join(linha) + r" \\")
    tex_linhas.extend(
        [
            r"\bottomrule",
            r"\end{tabular}%",
            r"}",
            r"\end{table}",
        ]
    )
    return "\n".join(tex_linhas)


def exportar_tabelas(
    exp1: Sequence[Mapping[str, Any]],
    exp2_bruto: Sequence[Mapping[str, Any]],
    exp2_resumo: Sequence[Mapping[str, Any]],
    exp3_resumo: Sequence[Mapping[str, Any]],
    dir_tabelas: Path,
) -> None:
    """Gera automaticamente as 4 tabelas oficiais em Markdown alinhado (.md) e LaTeX (.tex)."""
    dir_tabelas.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # Tabela 01 — Comparacao BFS x DFS x Dijkstra no cenario base (Secao 14 + Secao 25)
    # ------------------------------------------------------------------
    base_n100 = next((r for r in exp1 if r["N"] == N_PADRAO), exp1[0])
    cab_t1 = [
        "Algoritmo", "Encontrou?", "Vértices Visitados",
        "Vértices no Caminho", "Arestas no Caminho",
        "Distância Total", "Tempo (ms)",
    ]
    linhas_t1 = [
        [
            "BFS", _fmt(base_n100["encontrou_caminho"]), str(base_n100["visitados_bfs"]),
            str(base_n100["vertices_cam_bfs"]), _fmt(base_n100["arestas_cam_bfs"], 0),
            _fmt(base_n100["dist_bfs"], 2), _fmt(base_n100["tempo_bfs_ms"], 3),
        ],
        [
            "DFS", _fmt(base_n100["encontrou_caminho"]), str(base_n100["visitados_dfs"]),
            str(base_n100["vertices_cam_dfs"]), _fmt(base_n100["arestas_cam_dfs"], 0),
            _fmt(base_n100["dist_dfs"], 2), _fmt(base_n100["tempo_dfs_ms"], 3),
        ],
        [
            "Dijkstra", _fmt(base_n100["encontrou_caminho"]), str(base_n100["visitados_dijkstra"]),
            str(base_n100["vertices_cam_dijkstra"]), _fmt(base_n100["arestas_cam_dijkstra"], 0),
            _fmt(base_n100["dist_dijkstra"], 2), _fmt(base_n100["tempo_dijkstra_ms"], 3),
        ],
    ]
    md_t1 = "\n".join([
        f"# Tabela 1 — Comparação BFS × DFS × Dijkstra no Cenário Base (Seções 14 e 25)",
        "",
        f"> **Configuração:** Mapa oficial `seed = {base_n100['seed_mapa']}` "
        f"(sub-seed PRM `{base_n100['seed_prm']}`), `N = {base_n100['N']}`, `k = {base_n100['k']}`, "
        f"`Vértices = {base_n100['vertices']}`, `Arestas = {base_n100['arestas']}`, "
        f"`Grau médio = {base_n100['grau_medio']:.2f}`.",
        "",
        _alinhar_tabela_markdown(cab_t1, linhas_t1, ["l", "c", "r", "r", "r", "r", "r"]),
        "",
    ])
    (dir_tabelas / "tabela_01_comparacao_buscas_seed102.md").write_text(md_t1, encoding="utf-8")
    tex_t1 = _montar_tabela_latex(
        cab_t1,
        linhas_t1,
        legenda_tex=r"Comparação direta entre BFS, DFS e Dijkstra sobre o mesmo grafo PRM no cenário base (\texttt{seed=102}, $N=100$, $k=5$).",
        label_tex="tab:comparacao_buscas_base",
        alinhamento_tex="lcrrrrr",
    )
    (dir_tabelas / "tabela_01_comparacao_buscas_seed102.tex").write_text(tex_t1 + "\n", encoding="utf-8")

    # ------------------------------------------------------------------
    # Tabela 02 — Experimento 1: Mapa Base Oficial (seed=102, k=5, N in {50, 100, 200, 500})
    # Todas as 10 metricas obrigatorias da Secao 16 divididas em 2 sub-tabelas limpas!
    # ------------------------------------------------------------------
    cab_t2a = [
        "N", "Vértices", "Arestas", "Grau Médio", "Componentes",
        "Achou?", "Tempo PRM (ms)",
    ]
    linhas_t2a = [
        [
            str(r["N"]), str(r["vertices"]), str(r["arestas"]), _fmt(r["grau_medio"], 2),
            str(r["componentes"]), _fmt(r["encontrou_caminho"]), _fmt(r["tempo_construcao_ms"], 2),
        ]
        for r in exp1
    ]

    cab_t2b = [
        "N",
        "Vis. BFS", "Vis. DFS", "Vis. Dijk.",
        "Arestas BFS", "Arestas DFS", "Arestas Dijk.",
        "Dist. BFS", "Dist. DFS", "Dist. Dijk.",
        "Tempo BFS (ms)", "Tempo DFS (ms)", "Tempo Dijk. (ms)",
    ]
    linhas_t2b = [
        [
            str(r["N"]),
            str(r["visitados_bfs"]), str(r["visitados_dfs"]), str(r["visitados_dijkstra"]),
            _fmt(r["arestas_cam_bfs"], 0), _fmt(r["arestas_cam_dfs"], 0), _fmt(r["arestas_cam_dijkstra"], 0),
            _fmt(r["dist_bfs"], 2), _fmt(r["dist_dfs"], 2), _fmt(r["dist_dijkstra"], 2),
            _fmt(r["tempo_bfs_ms"], 3), _fmt(r["tempo_dfs_ms"], 3), _fmt(r["tempo_dijkstra_ms"], 3),
        ]
        for r in exp1
    ]

    md_t2 = "\n".join([
        f"# Tabela 2 — Experimento 1: Escalabilidade em N no Mapa Base Oficial (Seções 16 e 17)",
        "",
        f"> **Configuração:** `seed = {SEED_BASE}`, `k = {K_PADRAO}` fixo, variando `N = 50, 100, 200, 500`.",
        "",
        "## Parte A — Estrutura do Grafo PRM e Tempo de Construção",
        "",
        _alinhar_tabela_markdown(cab_t2a, linhas_t2a, ["r", "r", "r", "r", "r", "c", "r"]),
        "",
        "## Parte B — Desempenho das Buscas (BFS × DFS × Dijkstra)",
        "",
        _alinhar_tabela_markdown(cab_t2b, linhas_t2b, ["r"] * len(cab_t2b)),
        "",
    ])
    (dir_tabelas / "tabela_02_exp1_mapa_base_seed102.md").write_text(md_t2, encoding="utf-8")

    # Versao LaTeX compacta (todas as 10 metricas + Dijkstra)
    cab_t2_tex = [
        "N", "Vért.", "Arestas", "Grau Méd.", "Achou?",
        "Vis. (B/D/Dj)", "Arest. Cam. (B/D/Dj)",
        "Dist. BFS", "Dist. DFS", "Dist. Dijk.",
        "PRM (ms)", "Buscas ms (B/D/Dj)",
    ]
    linhas_t2_tex = [
        [
            str(r["N"]), str(r["vertices"]), str(r["arestas"]), _fmt(r["grau_medio"], 2),
            _fmt(r["encontrou_caminho"]),
            f"{r['visitados_bfs']} / {r['visitados_dfs']} / {r['visitados_dijkstra']}",
            f"{_fmt(r['arestas_cam_bfs'], 0)} / {_fmt(r['arestas_cam_dfs'], 0)} / {_fmt(r['arestas_cam_dijkstra'], 0)}",
            _fmt(r["dist_bfs"], 2), _fmt(r["dist_dfs"], 2), _fmt(r["dist_dijkstra"], 2),
            _fmt(r["tempo_construcao_ms"], 2),
            f"{_fmt(r['tempo_bfs_ms'], 3)} / {_fmt(r['tempo_dfs_ms'], 3)} / {_fmt(r['tempo_dijkstra_ms'], 3)}",
        ]
        for r in exp1
    ]
    tex_t2 = _montar_tabela_latex(
        cab_t2_tex,
        linhas_t2_tex,
        legenda_tex=r"Resultados completos do Experimento 1 no mapa base oficial (\texttt{seed=102}, $k=5$) variando $N$ (B=BFS, D=DFS, Dj=Dijkstra).",
        label_tex="tab:exp1_mapa_base",
        alinhamento_tex="rrrrcccrrrrr",
    )
    (dir_tabelas / "tabela_02_exp1_mapa_base_seed102.tex").write_text(tex_t2 + "\n", encoding="utf-8")

    # ------------------------------------------------------------------
    # Tabela 03 — Experimento 2: Generalizacao Multi-Mapa (5 mapas: seeds 101..105, k=5)
    # ------------------------------------------------------------------
    cab_t3a = [
        "N", "Sucesso", "Arestas (média ± dp)", "Grau Médio",
        "Componentes", "Tempo PRM (ms)",
    ]
    linhas_t3a_md, linhas_t3a_tex = [], []
    for r in exp2_resumo:
        suc_md = f"{r['sucessos']}/{r['total_mapas']} ({r['taxa_sucesso_pct']:.0f}%)"
        suc_tx = f"{r['sucessos']}/{r['total_mapas']} ({r['taxa_sucesso_pct']:.0f}\\%)"
        linhas_t3a_md.append([
            str(r["N"]), suc_md,
            _fmt_pm(r["arestas"], r["arestas_std"], 1, False),
            _fmt_pm(r["grau_medio"], r["grau_medio_std"], 2, False),
            _fmt_pm(r["componentes"], r["componentes_std"], 2, False),
            _fmt_pm(r["tempo_construcao_ms"], r["tempo_construcao_ms_std"], 1, False),
        ])
        linhas_t3a_tex.append([
            str(r["N"]), suc_tx,
            _fmt_pm(r["arestas"], r["arestas_std"], 1, True),
            _fmt_pm(r["grau_medio"], r["grau_medio_std"], 2, True),
            _fmt_pm(r["componentes"], r["componentes_std"], 2, True),
            _fmt_pm(r["tempo_construcao_ms"], r["tempo_construcao_ms_std"], 1, True),
        ])

    cab_t3b = [
        "N",
        "Vis. BFS", "Vis. DFS", "Vis. Dijk.",
        "Arestas BFS", "Arestas DFS", "Arestas Dijk.",
        "Dist. BFS", "Dist. DFS", "Dist. Dijk.",
    ]
    linhas_t3b_md, linhas_t3b_tex = [], []
    for r in exp2_resumo:
        linhas_t3b_md.append([
            str(r["N"]),
            _fmt_pm(r["visitados_bfs"], r["visitados_bfs_std"], 1, False),
            _fmt_pm(r["visitados_dfs"], r["visitados_dfs_std"], 1, False),
            _fmt_pm(r["visitados_dijkstra"], r["visitados_dijkstra_std"], 1, False),
            _fmt_pm(r["arestas_cam_bfs"], r["arestas_cam_bfs_std"], 1, False),
            _fmt_pm(r["arestas_cam_dfs"], r["arestas_cam_dfs_std"], 1, False),
            _fmt_pm(r["arestas_cam_dijkstra"], r["arestas_cam_dijkstra_std"], 1, False),
            _fmt_pm(r["dist_bfs"], r["dist_bfs_std"], 2, False),
            _fmt_pm(r["dist_dfs"], r["dist_dfs_std"], 2, False),
            _fmt_pm(r["dist_dijkstra"], r["dist_dijkstra_std"], 2, False),
        ])
        linhas_t3b_tex.append([
            str(r["N"]),
            _fmt_pm(r["visitados_bfs"], r["visitados_bfs_std"], 1, True),
            _fmt_pm(r["visitados_dfs"], r["visitados_dfs_std"], 1, True),
            _fmt_pm(r["visitados_dijkstra"], r["visitados_dijkstra_std"], 1, True),
            _fmt_pm(r["arestas_cam_bfs"], r["arestas_cam_bfs_std"], 1, True),
            _fmt_pm(r["arestas_cam_dfs"], r["arestas_cam_dfs_std"], 1, True),
            _fmt_pm(r["arestas_cam_dijkstra"], r["arestas_cam_dijkstra_std"], 1, True),
            _fmt_pm(r["dist_bfs"], r["dist_bfs_std"], 2, True),
            _fmt_pm(r["dist_dfs"], r["dist_dfs_std"], 2, True),
            _fmt_pm(r["dist_dijkstra"], r["dist_dijkstra_std"], 2, True),
        ])

    # Detalhamento individual por mapa (para consulta facil no Markdown)
    cab_t3_det = [
        "Seed", "N", "Arestas", "Grau Médio", "Achou?",
        "Vis. BFS", "Vis. DFS", "Dist. BFS", "Dist. DFS", "Dist. Dijk.", "PRM (ms)",
    ]
    linhas_t3_det = [
        [
            str(r["seed_mapa"]), str(r["N"]), str(r["arestas"]), _fmt(r["grau_medio"], 2),
            _fmt(r["encontrou_caminho"]),
            str(r["visitados_bfs"]), str(r["visitados_dfs"]),
            _fmt(r["dist_bfs"], 2), _fmt(r["dist_dfs"], 2), _fmt(r["dist_dijkstra"], 2),
            _fmt(r["tempo_construcao_ms"], 2),
        ]
        for r in exp2_bruto
    ]

    md_t3 = "\n".join([
        "# Tabela 3 — Experimento 2: Escalabilidade Estatística Multi-Mapa (5 Mapas, k = 5)",
        "",
        "> **Configuração:** 5 mapas reprodutíveis (`seeds = 101, 102, 103, 104, 105`), `k = 5` fixo, `N = 50, 100, 200, 500`.",
        "> **Nota metodológica:** Métricas estruturais (arestas, grau, componentes, tempo PRM e visitados) são médias dos 5 mapas; métricas de caminho (arestas e distância) são calculadas exclusivamente sobre os mapas em que houve caminho válido.",
        "",
        "## Parte A — Métricas Estruturais e Taxa de Sucesso (Média ± Desvio Padrão)",
        "",
        _alinhar_tabela_markdown(cab_t3a, linhas_t3a_md, ["r", "c", "c", "c", "c", "c"]),
        "",
        "## Parte B — Métricas das Buscas (Média ± Desvio Padrão)",
        "",
        _alinhar_tabela_markdown(cab_t3b, linhas_t3b_md, ["r"] + ["c"] * (len(cab_t3b) - 1)),
        "",
        "## Parte C — Detalhamento Individual dos 5 Mapas (20 Execuções)",
        "",
        _alinhar_tabela_markdown(cab_t3_det, linhas_t3_det, ["r", "r", "r", "r", "c", "r", "r", "r", "r", "r", "r"]),
        "",
    ])
    (dir_tabelas / "tabela_03_exp2_multimapa_N.md").write_text(md_t3, encoding="utf-8")

    # Versao LaTeX agregada limpa (encaixa perfeitamente na pagina!)
    cab_t3_tex = [
        "N", "Sucesso", "Arestas", "Grau Méd.", "PRM (ms)",
        "Vis. BFS", "Vis. DFS", "Dist. BFS", "Dist. DFS", "Dist. Dijk.",
    ]
    linhas_t3_tex = [
        [
            str(r["N"]),
            f"{r['sucessos']}/{r['total_mapas']} ({r['taxa_sucesso_pct']:.0f}\\%)",
            _fmt_pm(r["arestas"], r["arestas_std"], 1, True),
            _fmt_pm(r["grau_medio"], r["grau_medio_std"], 2, True),
            _fmt_pm(r["tempo_construcao_ms"], r["tempo_construcao_ms_std"], 1, True),
            _fmt_pm(r["visitados_bfs"], r["visitados_bfs_std"], 1, True),
            _fmt_pm(r["visitados_dfs"], r["visitados_dfs_std"], 1, True),
            _fmt_pm(r["dist_bfs"], r["dist_bfs_std"], 2, True),
            _fmt_pm(r["dist_dfs"], r["dist_dfs_std"], 2, True),
            _fmt_pm(r["dist_dijkstra"], r["dist_dijkstra_std"], 2, True),
        ]
        for r in exp2_resumo
    ]
    tex_t3 = _montar_tabela_latex(
        cab_t3_tex,
        linhas_t3_tex,
        legenda_tex=r"Resultados agregados do Experimento 2 (média $\pm$ desvio padrão em 5 mapas: \texttt{seeds 101--105}, $k=5$). Distâncias calculadas sobre mapas resolvidos.",
        label_tex="tab:exp2_multimapa_n",
        alinhamento_tex="rccccccccc",
    )
    (dir_tabelas / "tabela_03_exp2_multimapa_N.tex").write_text(tex_t3 + "\n", encoding="utf-8")

    # ------------------------------------------------------------------
    # Tabela 04 — Experimento 3: Sensibilidade de k (5 mapas: seeds 101..105, N=100)
    # ------------------------------------------------------------------
    cab_t4 = [
        "k", "Sucesso", "Componentes", "Arestas (média ± dp)",
        "Grau Médio", "Colisão (%)", "PRM (ms)",
        "Dist. BFS", "Dist. Dijkstra",
    ]
    linhas_t4_md, linhas_t4_tex = [], []
    for r in exp3_resumo:
        suc_md = f"{r['sucessos']}/{r['total_mapas']} ({r['taxa_sucesso_pct']:.0f}%)"
        suc_tx = f"{r['sucessos']}/{r['total_mapas']} ({r['taxa_sucesso_pct']:.0f}\\%)"
        linhas_t4_md.append([
            str(r["k"]), suc_md,
            _fmt_pm(r["componentes"], r["componentes_std"], 2, False),
            _fmt_pm(r["arestas"], r["arestas_std"], 1, False),
            _fmt_pm(r["grau_medio"], r["grau_medio_std"], 2, False),
            _fmt_pm(r["taxa_colisao_pct"], r["taxa_colisao_pct_std"], 1, False),
            _fmt_pm(r["tempo_construcao_ms"], r["tempo_construcao_ms_std"], 1, False),
            _fmt_pm(r["dist_bfs"], r["dist_bfs_std"], 2, False),
            _fmt_pm(r["dist_dijkstra"], r["dist_dijkstra_std"], 2, False),
        ])
        linhas_t4_tex.append([
            str(r["k"]), suc_tx,
            _fmt_pm(r["componentes"], r["componentes_std"], 2, True),
            _fmt_pm(r["arestas"], r["arestas_std"], 1, True),
            _fmt_pm(r["grau_medio"], r["grau_medio_std"], 2, True),
            _fmt_pm(r["taxa_colisao_pct"], r["taxa_colisao_pct_std"], 1, True),
            _fmt_pm(r["tempo_construcao_ms"], r["tempo_construcao_ms_std"], 1, True),
            _fmt_pm(r["dist_bfs"], r["dist_bfs_std"], 2, True),
            _fmt_pm(r["dist_dijkstra"], r["dist_dijkstra_std"], 2, True),
        ])

    md_t4 = "\n".join([
        "# Tabela 4 — Experimento 3: Sensibilidade do Parâmetro k (5 Mapas, N = 100)",
        "",
        "> **Configuração:** 5 mapas reprodutíveis (`seeds = 101, 102, 103, 104, 105`), `N = 100` fixo, variando `k = 2, 3, 5, 10, 20` (Questões 18h, 18i e 18j).",
        "",
        _alinhar_tabela_markdown(cab_t4, linhas_t4_md, ["r", "c", "c", "c", "c", "c", "c", "c", "c"]),
        "",
    ])
    (dir_tabelas / "tabela_04_exp3_sensibilidade_k.md").write_text(md_t4, encoding="utf-8")
    tex_t4 = _montar_tabela_latex(
        cab_t4,
        linhas_t4_tex,
        legenda_tex=r"Análise de sensibilidade do parâmetro $k$ no Experimento 3 (média $\pm$ desvio padrão em 5 mapas: \texttt{seeds 101--105}, $N=100$).",
        label_tex="tab:exp3_sensibilidade_k",
        alinhamento_tex="rcccccccc",
    )
    (dir_tabelas / "tabela_04_exp3_sensibilidade_k.tex").write_text(tex_t4 + "\n", encoding="utf-8")


def executar_todos_experimentos(
    dir_resultados: str | Path = "resultados",
    dpi: int = 300,
) -> dict[str, Any]:
    """Executa o protocolo experimental completo e gera todos os artefatos oficiais."""
    base = Path(dir_resultados)
    dir_dados = base / "dados"
    dir_tabelas = base / "tabelas"
    dir_fig_base = base / "figuras" / "cenario_base"
    dir_fig_rast = base / "figuras" / "rastreabilidade"
    dir_fig_exp = base / "figuras" / "experimentos"

    # 1. Cenario Base Oficial (seed=102, N=100, k=5) -> figuras limpas + rastreabilidade
    mapa_base = gerar_mapa(seed=SEED_BASE)
    prm_base = construir_prm(mapa_base, num_amostras=N_PADRAO, k=K_PADRAO)
    buscas_base = executar_todas_buscas(prm_base.grafo, ID_INICIO, ID_OBJETIVO)

    plotar_mapa(mapa_base, dir_fig_base / "01_mapa.png", dpi=dpi)
    plotar_prm(mapa_base, prm_base, dir_fig_base / "02_prm.png", dpi=dpi)
    plotar_busca(mapa_base, prm_base, buscas_base["BFS"], dir_fig_base / "03_bfs.png", dpi=dpi)
    plotar_busca(mapa_base, prm_base, buscas_base["DFS"], dir_fig_base / "04_dfs.png", dpi=dpi)
    plotar_busca(mapa_base, prm_base, buscas_base["Dijkstra"], dir_fig_base / "05_dijkstra.png", dpi=dpi)
    plotar_comparativo_buscas(mapa_base, prm_base, buscas_base, dir_fig_base / "06_comparativo_buscas.png", dpi=dpi)

    # Figuras anotadas de rastreabilidade (IDs e pesos para auditoria com a Lista de Adjacencia)
    plotar_busca(
        mapa_base, prm_base, buscas_base["BFS"],
        dir_fig_rast / "bfs_rastreavel.png", mostrar_rotulos_caminho=True, dpi=dpi,
    )
    plotar_busca(
        mapa_base, prm_base, buscas_base["DFS"],
        dir_fig_rast / "dfs_rastreavel.png", mostrar_rotulos_caminho=True, dpi=dpi,
    )
    plotar_busca(
        mapa_base, prm_base, buscas_base["Dijkstra"],
        dir_fig_rast / "dijkstra_rastreavel.png", mostrar_rotulos_caminho=True, dpi=dpi,
    )

    # 2. Executar os 3 experimentos cientificos
    exp1 = experimento_mapa_base(seed=SEED_BASE, valores_n=VALORES_N, k=K_PADRAO)
    exp2_bruto, exp2_resumo = experimento_multimapa_n(seeds=SEEDS_MULTIMAPA, valores_n=VALORES_N, k=K_PADRAO)
    exp3_bruto, exp3_resumo = experimento_sensibilidade_k(seeds=SEEDS_MULTIMAPA, num_amostras=N_PADRAO, valores_k=VALORES_K)

    # 3. Exportar CSVs, JSON consolidado e tabelas Markdown/LaTeX
    salvar_csv(exp1, dir_dados / "exp1_mapa_base_seed102.csv")
    salvar_csv(exp2_bruto, dir_dados / "exp2_multimapa_escalabilidade_N_bruto.csv")
    salvar_csv(exp2_resumo, dir_dados / "exp2_multimapa_escalabilidade_N_resumo.csv")
    salvar_csv(exp3_bruto, dir_dados / "exp3_multimapa_sensibilidade_k_bruto.csv")
    salvar_csv(exp3_resumo, dir_dados / "exp3_multimapa_sensibilidade_k_resumo.csv")

    consolidado: dict[str, Any] = {
        "configuracao": {
            "seed_base": SEED_BASE,
            "seeds_multimapa": list(SEEDS_MULTIMAPA),
            "valores_N": list(VALORES_N),
            "valores_k": list(VALORES_K),
            "N_padrao": N_PADRAO,
            "k_padrao": K_PADRAO,
        },
        "exp1_mapa_base_seed102": exp1,
        "exp2_multimapa_resumo_N": exp2_resumo,
        "exp3_multimapa_resumo_k": exp3_resumo,
    }
    salvar_json(consolidado, dir_dados / "resumo_experimentos.json")
    exportar_tabelas(exp1, exp2_bruto, exp2_resumo, exp3_resumo, dir_tabelas)

    # 4. Figuras cientificas dos experimentos (ordem 01 a 09, nomes autoexplicativos)
    mapas_suite = [gerar_mapa(seed=s) for s in SEEDS_MULTIMAPA]
    plotar_mosaico_mapas(mapas_suite, dir_fig_exp / "01_5mapas_101_105.png", dpi=dpi)

    # 02 a 06: Painel 2x4 por mapa (cima: PRM variando N; baixo: buscas variando N)
    dpi_painel = min(dpi, 220)
    for indice_fig, mapa in enumerate(mapas_suite, start=2):
        resultados_por_n = []
        for n_val in VALORES_N:
            prm_nm = construir_prm(mapa, num_amostras=n_val, k=K_PADRAO)
            res_nm = executar_todas_buscas(prm_nm.grafo, ID_INICIO, ID_OBJETIVO)
            comps_nm = contar_componentes_conexos(prm_nm.grafo)
            resultados_por_n.append((prm_nm, res_nm, comps_nm))

        plotar_painel_prm_e_buscas_mapa(
            mapa=mapa,
            valores_n=VALORES_N,
            resultados_por_n=resultados_por_n,
            k=K_PADRAO,
            caminho_arquivo=dir_fig_exp / f"{indice_fig:02d}_prm_e_busca{mapa.seed}.png",
            dpi=dpi_painel,
        )

    # 07 a 09: Graficos analiticos de curvas no final
    plotar_escalabilidade_n(
        exp1,
        dir_fig_exp / "07_grafico_escalabilidade_N_seed102.png",
        titulo_extra=f"Mapa Oficial (seed={SEED_BASE}, k={K_PADRAO})",
        dpi=dpi,
    )
    plotar_escalabilidade_n(
        exp2_resumo,
        dir_fig_exp / "08_grafico_escalabilidade_N_5mapas.png",
        titulo_extra=f"Média ± DP em 5 Mapas (seeds {SEEDS_MULTIMAPA[0]}–{SEEDS_MULTIMAPA[-1]}, k={K_PADRAO})",
        dpi=dpi,
    )
    plotar_sensibilidade_k(
        exp3_resumo,
        dir_fig_exp / "09_grafico_sensibilidade_k_5mapas.png",
        titulo_extra=f"Média ± DP em 5 Mapas (seeds {SEEDS_MULTIMAPA[0]}–{SEEDS_MULTIMAPA[-1]}, N={N_PADRAO})",
        dpi=dpi,
    )

    return consolidado


if __name__ == "__main__":
    print("Executando protocolo experimental completo (3 experimentos + figuras 300 DPI)...")
    resumo = executar_todos_experimentos()
    print("Experimentos concluidos! Artefatos salvos em resultados/.")
    print(f"  - Experimento 1 (seed={SEED_BASE}): {len(resumo['exp1_mapa_base_seed102'])} configuracoes de N")
    print(f"  - Experimento 2 (5 mapas x N): {len(resumo['exp2_multimapa_resumo_N'])} niveis agregados")
    print(f"  - Experimento 3 (5 mapas x k): {len(resumo['exp3_multimapa_resumo_k'])} niveis agregados")
