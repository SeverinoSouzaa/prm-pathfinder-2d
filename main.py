"""Ponto de entrada principal (CLI) do PRM Pathfinder 2D.

Executa o pipeline completo de planejamento de caminhos em ambiente continuo 2D:
    Gerar mapa -> Validar alcancabilidade por grade -> Construir PRM e Grafo
    (Lista de Adjacencia) -> Executar BFS, DFS e Dijkstra -> Reconstruir
    caminhos -> Exibir metricas e Visualizar.

Permite parametrizar em tempo real via linha de comando: seed, posicao inicial S
(--inicio), objetivo G (--objetivo), numero de amostras N (--amostras), numero
de vizinhos k (--k), numero de obstaculos (--obstaculos), exibicao da ordem de
visita (--mostrar-visitas), modo de rastreabilidade visual (--rotulos),
bateria completa de experimentos (--experimentos) e painel web (--web).

Exemplos de uso:
    python main.py
    python main.py --seed 102 --amostras 200 --k 8 --inicio 10 20 --objetivo 85 90
    python main.py --rotulos --mostrar-adj 10 --mostrar-visitas
    python main.py --experimentos
    python main.py --web --porta 8000
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence

from buscas import contar_componentes_conexos, executar_todas_buscas
from experimentos import K_PADRAO, N_PADRAO, SEED_BASE, executar_todos_experimentos
from mapa import gerar_mapa
from prm import ID_INICIO, ID_OBJETIVO, construir_prm
from visualizacao import (
    plotar_busca,
    plotar_comparativo_buscas,
    plotar_mapa,
    plotar_prm,
)


def criar_parser() -> argparse.ArgumentParser:
    """Constroi o parser de argumentos da interface de linha de comando."""
    parser = argparse.ArgumentParser(
        prog="main.py",
        description=(
            "Planejamento de Caminhos 2D com Roadmap Probabilistico (PRM), "
            "Grafos Ponderados por Lista de Adjacencia, BFS, DFS e Dijkstra."
        ),
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=SEED_BASE,
        help=f"Seed para reproducao do mapa e derivacao da sub-seed do PRM (padrao: {SEED_BASE}).",
    )
    parser.add_argument(
        "-N",
        "--amostras",
        type=int,
        default=N_PADRAO,
        help=f"Quantidade N de amostras aleatorias livres do PRM (padrao: {N_PADRAO}).",
    )
    parser.add_argument(
        "-k",
        "--k",
        type=int,
        default=K_PADRAO,
        help=f"Numero k de vizinhos mais proximos por vertice (padrao: {K_PADRAO}).",
    )
    parser.add_argument(
        "--inicio",
        type=float,
        nargs=2,
        metavar=("SX", "SY"),
        default=(5.0, 5.0),
        help="Coordenadas (x, y) da posicao inicial S (padrao: 5 5).",
    )
    parser.add_argument(
        "--objetivo",
        type=float,
        nargs=2,
        metavar=("GX", "GY"),
        default=(95.0, 95.0),
        help="Coordenadas (x, y) da posicao objetivo G (padrao: 95 95).",
    )
    parser.add_argument(
        "--obstaculos",
        type=int,
        default=10,
        help="Quantidade de obstaculos retangulares no ambiente (padrao: 10).",
    )
    parser.add_argument(
        "--mostrar-adj",
        type=int,
        default=6,
        help="Quantidade de vertices exibidos da Lista de Adjacencia no terminal (padrao: 6; 0 oculta).",
    )
    parser.add_argument(
        "--mostrar-visitas",
        action="store_true",
        help="Imprime no terminal a ordem completa de visitacao de vertices para BFS, DFS e Dijkstra.",
    )
    parser.add_argument(
        "--rotulos",
        action="store_true",
        help="Inclui IDs dos vertices (v0, v17...) e pesos das arestas nos mapas de busca.",
    )
    parser.add_argument(
        "--sem-figuras",
        action="store_true",
        help="Executa somente no terminal sem salvar imagens PNG.",
    )
    parser.add_argument(
        "--mostrar",
        action="store_true",
        help="Exibe as figuras interativamente na tela (requer interface grafica).",
    )
    parser.add_argument(
        "--saida",
        type=str,
        default=None,
        help="Diretorio de saida para as figuras (padrao: resultados/figuras/execucoes_custom/...).",
    )
    parser.add_argument(
        "--experimentos",
        action="store_true",
        help="Executa toda a bateria dos 3 experimentos cientificos e regenera resultados/.",
    )
    parser.add_argument(
        "--web",
        action="store_true",
        help="Inicia o visualizador web interativo conectado ao backend real.",
    )
    parser.add_argument(
        "--host",
        type=str,
        default="127.0.0.1",
        help="Endereco de escuta do servidor web quando usado com --web (padrao: 127.0.0.1).",
    )
    parser.add_argument(
        "--porta",
        type=int,
        default=8000,
        help="Porta HTTP do servidor web quando usado com --web (padrao: 8000).",
    )
    return parser


def _imprimir_resumo_execucao(
    mapa,
    prm,
    resultados,
    componentes: int,
    limite_adj: int,
    mostrar_visitas: bool = False,
) -> None:
    """Imprime relatorio tabular completo da execucao no terminal."""
    g = prm.grafo
    print("=" * 80)
    print("  PRM PATHFINDER 2D — PIPELINE DE PLANEJAMENTO DE CAMINHOS")
    print("=" * 80)
    print(
        f"Ambiente : {mapa.largura:.0f}x{mapa.altura:.0f} | seed={mapa.seed} "
        f"(sub-seed PRM={prm.seed}) | obstaculos={len(mapa.obstaculos)} "
        f"(ocupacao~{mapa.taxa_ocupacao_aproximada() * 100:.1f}%, tentativas={mapa.tentativas_geracao})"
    )
    print(f"Consulta : S={mapa.inicio} (v{ID_INICIO})  -->  G={mapa.objetivo} (v{ID_OBJETIVO})")
    print(
        f"PRM/Grafo: N={prm.num_amostras}, k={prm.k} | |V|={g.num_vertices} | "
        f"|E|={g.num_arestas} | grau medio={g.grau_medio():.2f} | "
        f"densidade={g.densidade():.4f} | componentes={componentes}"
    )
    print(
        f"Colisoes : amostras rejeitadas={prm.amostras_rejeitadas} "
        f"({prm.taxa_rejeicao_amostras * 100:.1f}%) | "
        f"arestas bloqueadas={prm.conexoes_bloqueadas}/{prm.conexoes_testadas} "
        f"({prm.taxa_colisao_arestas * 100:.1f}%) | "
        f"construcao={prm.tempo_construcao * 1000:.2f} ms"
    )
    print("-" * 80)
    print(
        f"{'Algoritmo':<10} {'Achou?':<8} {'Visitados':>10} {'Vert.Cam.':>10} "
        f"{'Arestas':>9} {'Distancia':>12} {'Tempo (ms)':>12}"
    )
    print("-" * 80)
    for nome in ("BFS", "DFS", "Dijkstra"):
        r = resultados[nome]
        achou = "Sim" if r.encontrou_caminho else "Nao"
        dist_str = f"{r.distancia_total:.2f}" if r.distancia_total is not None else "N/A"
        arestas_str = str(r.num_arestas_caminho) if r.encontrou_caminho else "-"
        print(
            f"{nome:<10} {achou:<8} {r.vertices_visitados:>10d} "
            f"{r.num_vertices_caminho:>10d} {arestas_str:>9} "
            f"{dist_str:>12} {r.tempo_execucao * 1000:>12.3f}"
        )
    print("=" * 80)

    print("\nCaminhos Reconstruidos:")
    for nome in ("BFS", "DFS", "Dijkstra"):
        r = resultados[nome]
        if r.encontrou_caminho:
            seq = " -> ".join(f"v{v}" for v in r.caminho)
            print(f"  {nome:<8} ({r.num_arestas_caminho} arestas, dist={r.distancia_total:.2f}): {seq}")
        else:
            print(f"  {nome:<8}: nenhum caminho encontrado entre v{ID_INICIO} e v{ID_OBJETIVO}.")

    if mostrar_visitas:
        print("\nOrdem Completa de Visitacao dos Vertices:")
        for nome in ("BFS", "DFS", "Dijkstra"):
            r = resultados[nome]
            seq_vis = ", ".join(f"v{v}" for v in r.ordem_visita)
            print(f"  {nome:<8} ({r.vertices_visitados} visitados): [{seq_vis}]")

    if limite_adj > 0:
        print(f"\nLista de Adjacencia (primeiros {min(limite_adj, g.num_vertices)} vertices):")
        print(g.formatar_lista_adjacencia(limite_vertices=limite_adj))


def executar_cenario_cli(args: argparse.Namespace) -> None:
    """Executa uma rodada unica configuravel via linha de comando."""
    inicio = (float(args.inicio[0]), float(args.inicio[1]))
    objetivo = (float(args.objetivo[0]), float(args.objetivo[1]))

    mapa = gerar_mapa(
        seed=args.seed,
        inicio=inicio,
        objetivo=objetivo,
        num_obstaculos=args.obstaculos,
    )
    prm = construir_prm(mapa, num_amostras=args.amostras, k=args.k)
    resultados = executar_todas_buscas(prm.grafo, ID_INICIO, ID_OBJETIVO)
    componentes = contar_componentes_conexos(prm.grafo)

    _imprimir_resumo_execucao(
        mapa=mapa,
        prm=prm,
        resultados=resultados,
        componentes=componentes,
        limite_adj=args.mostrar_adj,
        mostrar_visitas=args.mostrar_visitas,
    )

    if not args.sem_figuras:
        if args.saida is not None:
            dir_saida = Path(args.saida)
        else:
            dir_saida = (
                Path("resultados")
                / "figuras"
                / "execucoes_custom"
                / f"seed{args.seed}_N{args.amostras}_k{args.k}"
            )
        dir_saida.mkdir(parents=True, exist_ok=True)

        plotar_mapa(mapa, dir_saida / "01_mapa.png", mostrar=args.mostrar, dpi=200)
        plotar_prm(mapa, prm, dir_saida / "02_prm.png", mostrar=args.mostrar, dpi=200)
        plotar_busca(
            mapa, prm, resultados["BFS"],
            dir_saida / "03_bfs.png",
            mostrar=args.mostrar,
            mostrar_rotulos_caminho=args.rotulos,
            dpi=200,
        )
        plotar_busca(
            mapa, prm, resultados["DFS"],
            dir_saida / "04_dfs.png",
            mostrar=args.mostrar,
            mostrar_rotulos_caminho=args.rotulos,
            dpi=200,
        )
        plotar_busca(
            mapa, prm, resultados["Dijkstra"],
            dir_saida / "05_dijkstra.png",
            mostrar=args.mostrar,
            mostrar_rotulos_caminho=args.rotulos,
            dpi=200,
        )
        plotar_comparativo_buscas(
            mapa, prm, resultados,
            dir_saida / "06_comparativo.png",
            mostrar=args.mostrar,
            mostrar_rotulos_caminho=args.rotulos,
            dpi=200,
        )
        print(f"\nFiguras desta execucao salvas em: {dir_saida.resolve()}")


def main(argv: Sequence[str] | None = None) -> int:
    """Funcao principal executada via linha de comando."""
    parser = criar_parser()
    args = parser.parse_args(argv)

    if args.web:
        from visualizador_web.servidor import iniciar_servidor

        iniciar_servidor(host=args.host, porta=args.porta)
        return 0

    if args.experimentos:
        print("Executando bateria completa de experimentos cientificos...")
        resumo = executar_todos_experimentos()
        print("\nProtocolo experimental concluido com sucesso!")
        print(f"  - Experimento 1 (mapa base seed={SEED_BASE}): {len(resumo['exp1_mapa_base_seed102'])} niveis de N")
        print(f"  - Experimento 2 (5 mapas x N): {len(resumo['exp2_multimapa_resumo_N'])} niveis agregados")
        print(f"  - Experimento 3 (5 mapas x k): {len(resumo['exp3_multimapa_resumo_k'])} niveis agregados")
        print("  - Artefatos salvos em: resultados/dados, resultados/tabelas e resultados/figuras")
        return 0

    executar_cenario_cli(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
