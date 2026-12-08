"""Testes unitarios e de invariantes para o modulo prm.py."""

import math
import random
import pytest

from grafo import Grafo, distancia_euclidiana
from mapa import Mapa, Obstaculo, gerar_mapa
from prm import (
    ID_INICIO,
    ID_OBJETIVO,
    OFFSET_SUBSEED_PRM,
    amostrar_pontos_livres,
    construir_prm,
    derivar_seed_prm,
    encontrar_k_vizinhos_mais_proximos,
)


class TestAmostragemEKVizinhos:
    def test_amostrar_pontos_livres_respeita_obstaculos(self) -> None:
        mapa = gerar_mapa(seed=101)
        rng = random.Random(101)
        pontos, rejeitadas = amostrar_pontos_livres(mapa, num_amostras=100, rng=rng)

        assert len(pontos) == 100
        assert rejeitadas > 0
        assert all(mapa.ponto_livre(p) for p in pontos)

    def test_amostrar_em_mapa_vazio_sem_rejeicoes(self) -> None:
        mapa_livre = Mapa(obstaculos=[])
        pontos, rejeitadas = amostrar_pontos_livres(mapa_livre, 30, random.Random(7))

        assert len(pontos) == 30
        assert rejeitadas == 0

    def test_encontrar_k_vizinhos_ordem_crescente_e_sem_auto_vizinho(self) -> None:
        g = Grafo()
        g.adicionar_vertice(0, (0.0, 0.0))
        g.adicionar_vertice(1, (10.0, 0.0))
        g.adicionar_vertice(2, (3.0, 4.0))   # dist 5.0
        g.adicionar_vertice(3, (1.0, 0.0))   # dist 1.0
        g.adicionar_vertice(4, (0.0, 2.0))   # dist 2.0

        viz = encontrar_k_vizinhos_mais_proximos(g, 0, k=3)
        assert [vid for vid, _ in viz] == [3, 4, 2]
        assert math.isclose(viz[0][1], 1.0)
        assert math.isclose(viz[1][1], 2.0)
        assert math.isclose(viz[2][1], 5.0)

        # k = 0 retorna vazio; k > |V|-1 retorna todos os demais vertices
        assert encontrar_k_vizinhos_mais_proximos(g, 0, k=0) == []
        assert len(encontrar_k_vizinhos_mais_proximos(g, 0, k=50)) == 4


class TestConstruirPRM:
    def test_construcao_padrao_n100_k5_seed102(self) -> None:
        mapa = gerar_mapa()
        res = construir_prm(mapa, num_amostras=100, k=5)
        g = res.grafo

        # Sub-seed derivada deterministicamente de mapa.seed (102 -> 1102)
        assert mapa.seed == 102
        assert res.seed == derivar_seed_prm(102) == 102 + OFFSET_SUBSEED_PRM

        # Contagem exata: |V| = N + 2
        assert g.num_vertices == 102
        assert res.id_inicio == ID_INICIO
        assert res.id_objetivo == ID_OBJETIVO
        assert g.coordenada(ID_INICIO) == mapa.inicio
        assert g.coordenada(ID_OBJETIVO) == mapa.objetivo
        assert res.tempo_construcao >= 0.0

        # Contabilidade exata das conexoes testadas
        assert res.conexoes_testadas == g.num_arestas + res.conexoes_bloqueadas

        # Todos os vertices sao livres
        for vid in g.vertices():
            assert mapa.ponto_livre(g.coordenada(vid)) is True

        # Todas as arestas sao rigorosamente livres (incluindo zero corte de quina!)
        assert g.num_arestas > 0
        for u, v, peso in g.arestas():
            coord_u = g.coordenada(u)
            coord_v = g.coordenada(v)
            assert mapa.segmento_livre(coord_u, coord_v, verificacao_exata=True) is True
            assert all(not obs.intercepta_segmento(coord_u, coord_v) for obs in mapa.obstaculos)
            assert math.isclose(peso, distancia_euclidiana(coord_u, coord_v))

    def test_reprodutibilidade_e_isolamento_rng(self) -> None:
        mapa = gerar_mapa(seed=101)

        random.seed(777)
        esperado_global = random.random()

        random.seed(777)
        res_a = construir_prm(mapa, num_amostras=50, k=5, seed=101)
        obtido_global = random.random()
        assert obtido_global == esperado_global

        res_b = construir_prm(mapa, num_amostras=50, k=5, seed=101)
        res_c = construir_prm(mapa, num_amostras=50, k=5, seed=202)

        coords_a = [res_a.grafo.coordenada(v) for v in res_a.grafo.vertices()]
        coords_b = [res_b.grafo.coordenada(v) for v in res_b.grafo.vertices()]
        coords_c = [res_c.grafo.coordenada(v) for v in res_c.grafo.vertices()]

        assert coords_a == coords_b
        assert res_a.grafo.arestas() == res_b.grafo.arestas()
        assert coords_a != coords_c

    def test_nenhuma_aresta_atravessa_muro_completo(self) -> None:
        muro = Obstaculo(x=0.0, y=45.0, largura=100.0, altura=10.0)
        mapa_murado = Mapa(obstaculos=[muro])
        res = construir_prm(mapa_murado, num_amostras=60, k=10, seed=42)

        for u, v, _ in res.grafo.arestas():
            yu = res.grafo.coordenada(u)[1]
            yv = res.grafo.coordenada(v)[1]
            # Ambos os lados devem estar do mesmo lado do muro
            assert (yu < 45.0 and yv < 45.0) or (yu > 55.0 and yv > 55.0)

    def test_escalabilidade_em_n_e_sensibilidade_em_k(self) -> None:
        mapa = gerar_mapa(seed=101)

        # Variando N com k=5 fixo
        r50 = construir_prm(mapa, num_amostras=50, k=5, seed=101)
        r100 = construir_prm(mapa, num_amostras=100, k=5, seed=101)
        r200 = construir_prm(mapa, num_amostras=200, k=5, seed=101)
        assert r50.grafo.num_arestas < r100.grafo.num_arestas < r200.grafo.num_arestas

        # Variando k com N=100 e mesma seed (mesmos vertices)
        rk0 = construir_prm(mapa, num_amostras=100, k=0, seed=101)
        rk2 = construir_prm(mapa, num_amostras=100, k=2, seed=101)
        rk5 = construir_prm(mapa, num_amostras=100, k=5, seed=101)
        rk15 = construir_prm(mapa, num_amostras=100, k=15, seed=101)

        assert rk0.grafo.num_arestas == 0
        assert rk2.grafo.num_arestas < rk5.grafo.num_arestas < rk15.grafo.num_arestas
        assert rk2.grafo.grau_medio() < rk5.grafo.grau_medio() < rk15.grafo.grau_medio()

    def test_parametros_invalidos(self) -> None:
        mapa = gerar_mapa(seed=101)

        with pytest.raises(ValueError):
            construir_prm(mapa, num_amostras=-1)
        with pytest.raises(ValueError):
            construir_prm(mapa, k=-1)
        with pytest.raises(ValueError):
            construir_prm(mapa, passo_colisao=0.0)
