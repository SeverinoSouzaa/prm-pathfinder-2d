"""Testes unitarios e de invariantes para o modulo buscas.py."""

import math
import pytest

from buscas import (
    busca_dijkstra,
    busca_largura,
    busca_profundidade,
    contar_componentes_conexos,
    executar_todas_buscas,
    reconstruir_caminho,
)
from grafo import Grafo
from mapa import gerar_mapa
from prm import ID_INICIO, ID_OBJETIVO, construir_prm


class TestCasosControlados:
    def test_contraexemplo_questao_18g_menor_arestas_vs_menor_distancia(self) -> None:
        """Prova que BFS (menor numero de arestas) != Dijkstra (menor distancia)."""
        g = Grafo()
        g.adicionar_vertice(0, (0.0, 0.0))
        g.adicionar_vertice(1, (28.0, 0.0))
        g.adicionar_vertice(2, (10.0, 0.0))

        # Aresta direta cara (1 salto, peso 28.0) vs caminho de 2 saltos (peso 10 + 10 = 20.0)
        g.adicionar_aresta(0, 1, peso=28.0)
        g.adicionar_aresta(0, 2, peso=10.0)
        g.adicionar_aresta(2, 1, peso=10.0)

        bfs = busca_largura(g, 0, 1)
        dijk = busca_dijkstra(g, 0, 1)

        assert bfs.encontrou_caminho is True
        assert bfs.caminho == [0, 1]
        assert bfs.num_arestas_caminho == 1
        assert math.isclose(bfs.distancia_total or 0.0, 28.0)

        assert dijk.encontrou_caminho is True
        assert dijk.caminho == [0, 2, 1]
        assert dijk.num_arestas_caminho == 2
        assert math.isclose(dijk.distancia_total or 0.0, 20.0)
        assert dijk.distancia_total < bfs.distancia_total

    def test_bfs_vs_dfs_caminhos_distintos_em_grafo_com_ciclo(self) -> None:
        """BFS encontra atalho de 2 saltos; DFS mergulha fundo no primeiro ramo."""
        g = Grafo()
        for vid in range(6):
            g.adicionar_vertice(vid, (float(vid), 0.0))

        # Ramo longo (primeiro vizinho de 0 e o 1): 0 -> 1 -> 2 -> 3 -> 5 (4 arestas)
        g.adicionar_aresta(0, 1, peso=1.0)
        g.adicionar_aresta(1, 2, peso=1.0)
        g.adicionar_aresta(2, 3, peso=1.0)
        g.adicionar_aresta(3, 5, peso=1.0)
        # Ramo curto (segundo vizinho de 0 e o 4): 0 -> 4 -> 5 (2 arestas)
        g.adicionar_aresta(0, 4, peso=1.0)
        g.adicionar_aresta(4, 5, peso=1.0)

        bfs = busca_largura(g, 0, 5)
        dfs = busca_profundidade(g, 0, 5)

        assert bfs.caminho == [0, 4, 5]
        assert bfs.num_arestas_caminho == 2

        assert dfs.caminho == [0, 1, 2, 3, 5]
        assert dfs.num_arestas_caminho == 4
        assert bfs.num_arestas_caminho < dfs.num_arestas_caminho

    def test_grafo_desconexo_e_componentes_conexos(self) -> None:
        g = Grafo()
        g.adicionar_vertice(0, (0.0, 0.0))
        g.adicionar_vertice(1, (10.0, 0.0))
        g.adicionar_vertice(2, (50.0, 50.0))
        g.adicionar_vertice(3, (60.0, 50.0))
        g.adicionar_aresta(0, 1)
        g.adicionar_aresta(2, 3)

        assert contar_componentes_conexos(g) == 2

        resultados = executar_todas_buscas(g, inicio=0, objetivo=3)
        for res in resultados.values():
            assert res.encontrou_caminho is False
            assert res.caminho == []
            assert res.num_vertices_caminho == 0
            assert res.num_arestas_caminho == 0
            assert res.distancia_total is None
            assert res.vertices_visitados == 2  # visitou apenas o componente {0, 1}

    def test_inicio_igual_objetivo(self) -> None:
        g = Grafo()
        g.adicionar_vertice(0, (5.0, 5.0))
        resultados = executar_todas_buscas(g, inicio=0, objetivo=0)

        for res in resultados.values():
            assert res.encontrou_caminho is True
            assert res.caminho == [0]
            assert res.ordem_visita == [0]
            assert res.num_vertices_caminho == 1
            assert res.num_arestas_caminho == 0
            assert res.distancia_total == 0.0

    def test_reconstrucao_caminho_e_erros(self) -> None:
        pred = {0: None, 4: 0, 19: 4, 1: 19}
        assert reconstruir_caminho(pred, 0, 1) == [0, 4, 19, 1]
        assert reconstruir_caminho(pred, 0, 99) == []

        g = Grafo()
        g.adicionar_vertice(0, (0.0, 0.0))
        with pytest.raises(KeyError):
            busca_largura(g, 0, 99)
        with pytest.raises(KeyError):
            busca_profundidade(g, 99, 0)
        with pytest.raises(KeyError):
            busca_dijkstra(g, 0, 99)


class TestIntegracaoPRM:
    def test_invariantes_otimalidade_no_prm_oficial_seed_102(self) -> None:
        """Executa BFS, DFS e Dijkstra no mesmo PRM (seed=102, N=100, k=5)."""
        mapa = gerar_mapa(seed=102)
        prm = construir_prm(mapa, num_amostras=100, k=5)
        g = prm.grafo

        resultados = executar_todas_buscas(g, ID_INICIO, ID_OBJETIVO)
        bfs = resultados["BFS"]
        dfs = resultados["DFS"]
        dijk = resultados["Dijkstra"]

        for res in (bfs, dfs, dijk):
            assert res.encontrou_caminho is True
            assert res.caminho[0] == ID_INICIO
            assert res.caminho[-1] == ID_OBJETIVO
            assert res.distancia_total is not None
            assert math.isclose(res.distancia_total, g.custo_caminho(res.caminho))
            # Sem vertices repetidos na ordem de visita nem no caminho simples
            assert len(res.ordem_visita) == len(set(res.ordem_visita))
            assert len(res.caminho) == len(set(res.caminho))
            assert res.tempo_execucao >= 0.0

        # Invariante 1: BFS minimiza o numero de arestas
        assert bfs.num_arestas_caminho <= dfs.num_arestas_caminho
        assert bfs.num_arestas_caminho <= dijk.num_arestas_caminho

        # Invariante 2: Dijkstra minimiza a distancia geometrica total
        assert dijk.distancia_total <= bfs.distancia_total + 1e-9
        assert dijk.distancia_total <= dfs.distancia_total + 1e-9

    def test_falha_consistente_no_bolsao_seed_101_n100_k5(self) -> None:
        """Confirma que BFS, DFS e Dijkstra concordam quando G esta desconectado."""
        mapa = gerar_mapa(seed=101)
        prm = construir_prm(mapa, num_amostras=100, k=5)

        assert contar_componentes_conexos(prm.grafo) >= 2
        resultados = executar_todas_buscas(prm.grafo, ID_INICIO, ID_OBJETIVO)
        for res in resultados.values():
            assert res.encontrou_caminho is False
            assert res.distancia_total is None
