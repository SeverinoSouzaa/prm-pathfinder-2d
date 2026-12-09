"""Testes automatizados para o modulo visualizacao.py."""

from pathlib import Path
import pytest

from buscas import contar_componentes_conexos, executar_todas_buscas
from mapa import gerar_mapa
from prm import ID_INICIO, ID_OBJETIVO, construir_prm
from visualizacao import (
    plotar_busca,
    plotar_comparativo_buscas,
    plotar_escalabilidade_n,
    plotar_mapa,
    plotar_painel_prm_e_buscas_mapa,
    plotar_prm,
    plotar_sensibilidade_k,
)


def _eh_png_valido(caminho: Path) -> bool:
    """Confirma que o arquivo existe, nao esta vazio e possui assinatura PNG."""
    return caminho.exists() and caminho.stat().st_size > 1000 and caminho.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


class TestVisualizacaoEspacial:
    def test_gerar_figuras_mapa_prm_e_buscas(self, tmp_path: Path) -> None:
        mapa = gerar_mapa(seed=102)
        prm = construir_prm(mapa, num_amostras=100, k=5)
        resultados = executar_todas_buscas(prm.grafo, ID_INICIO, ID_OBJETIVO)

        arq_mapa = tmp_path / "mapa.png"
        arq_prm = tmp_path / "prm.png"
        arq_bfs = tmp_path / "bfs.png"
        arq_bfs_rot = tmp_path / "bfs_rotulos.png"
        arq_comp = tmp_path / "comparativo.png"

        plotar_mapa(mapa, caminho_arquivo=arq_mapa, dpi=100)
        plotar_prm(mapa, prm, caminho_arquivo=arq_prm, dpi=100)
        plotar_busca(mapa, prm, resultados["BFS"], caminho_arquivo=arq_bfs, dpi=100)
        plotar_busca(
            mapa,
            prm,
            resultados["BFS"],
            caminho_arquivo=arq_bfs_rot,
            mostrar_rotulos_caminho=True,
            dpi=100,
        )
        plotar_comparativo_buscas(mapa, prm, resultados, caminho_arquivo=arq_comp, dpi=100)

        for arq in (arq_mapa, arq_prm, arq_bfs, arq_bfs_rot, arq_comp):
            assert _eh_png_valido(arq)

    def test_plotar_busca_quando_nao_encontra_caminho(self, tmp_path: Path) -> None:
        mapa = gerar_mapa(seed=101)
        prm = construir_prm(mapa, num_amostras=100, k=5)
        resultados = executar_todas_buscas(prm.grafo, ID_INICIO, ID_OBJETIVO)

        arq = tmp_path / "falha_seed101.png"
        plotar_busca(mapa, prm, resultados["BFS"], caminho_arquivo=arq, dpi=100)
        assert _eh_png_valido(arq)


class TestVisualizacaoExperimentos:
    def test_plotar_escalabilidade_n_e_sensibilidade_k(self, tmp_path: Path) -> None:
        dados_n = [
            {
                "N": 50,
                "arestas": 140.0,
                "arestas_std": 8.0,
                "tempo_construcao_ms": 10.0,
                "tempo_construcao_ms_std": 1.2,
                "dist_bfs": 170.0,
                "dist_bfs_std": 10.0,
                "dist_dfs": 260.0,
                "dist_dfs_std": 35.0,
                "dist_dijkstra": 160.0,
                "dist_dijkstra_std": 9.0,
                "arestas_cam_bfs": 10.0,
                "arestas_cam_dfs": 22.0,
                "arestas_cam_dijkstra": 11.0,
            },
            {
                "N": 100,
                "arestas": 290.0,
                "arestas_std": 12.0,
                "tempo_construcao_ms": 22.0,
                "tempo_construcao_ms_std": 2.0,
                "dist_bfs": 165.0,
                "dist_bfs_std": 8.0,
                "dist_dfs": 280.0,
                "dist_dfs_std": 40.0,
                "dist_dijkstra": 155.0,
                "dist_dijkstra_std": 7.0,
                "arestas_cam_bfs": 14.0,
                "arestas_cam_dfs": 30.0,
                "arestas_cam_dijkstra": 15.0,
            },
        ]
        dados_k = [
            {
                "k": 2,
                "taxa_sucesso_pct": 20.0,
                "componentes": 5.2,
                "componentes_std": 1.1,
                "grau_medio": 2.4,
                "grau_medio_std": 0.2,
                "tempo_construcao_ms": 9.0,
                "tempo_construcao_ms_std": 0.8,
            },
            {
                "k": 5,
                "taxa_sucesso_pct": 80.0,
                "componentes": 1.4,
                "componentes_std": 0.5,
                "grau_medio": 5.7,
                "grau_medio_std": 0.3,
                "tempo_construcao_ms": 20.0,
                "tempo_construcao_ms_std": 1.5,
            },
        ]

        arq_n = tmp_path / "esc_n.png"
        arq_k = tmp_path / "sens_k.png"
        plotar_escalabilidade_n(dados_n, caminho_arquivo=arq_n, titulo_extra="Teste", dpi=100)
        plotar_sensibilidade_k(dados_k, caminho_arquivo=arq_k, titulo_extra="Teste", dpi=100)

        assert _eh_png_valido(arq_n)
        assert _eh_png_valido(arq_k)

    def test_painel_2x4_prm_e_buscas_por_mapa(self, tmp_path: Path) -> None:
        mapa = gerar_mapa(seed=102)
        valores_n = (30, 60)
        resultados_por_n = []
        for n_val in valores_n:
            prm = construir_prm(mapa, num_amostras=n_val, k=5)
            res = executar_todas_buscas(prm.grafo, ID_INICIO, ID_OBJETIVO)
            resultados_por_n.append((prm, res, contar_componentes_conexos(prm.grafo)))

        arq = tmp_path / "painel_2x2.png"
        plotar_painel_prm_e_buscas_mapa(
            mapa, valores_n, resultados_por_n, k=5, caminho_arquivo=arq, dpi=80
        )
        assert _eh_png_valido(arq)

    def test_validacao_entradas_vazias(self) -> None:
        mapa = gerar_mapa(seed=102)
        prm = construir_prm(mapa, num_amostras=20, k=3)
        with pytest.raises(ValueError):
            plotar_comparativo_buscas(mapa, prm, {})
        with pytest.raises(ValueError):
            plotar_escalabilidade_n([])
        with pytest.raises(ValueError):
            plotar_sensibilidade_k([])
