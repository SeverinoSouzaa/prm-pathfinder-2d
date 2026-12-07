"""Testes unitarios e de invariantes para o modulo grafo.py."""

import math
import pytest

from grafo import Grafo, distancia_euclidiana


class TestDistanciaEuclidiana:
    def test_triangulo_3_4_5(self) -> None:
        assert math.isclose(distancia_euclidiana((0.0, 0.0), (3.0, 4.0)), 5.0)

    def test_axiomas_espaco_metrico_lavalle(self) -> None:
        """Verifica os 4 axiomas de metrica L2 (LaValle, Secao 5.1.1)."""
        a = (2.0, 3.0)
        b = (10.0, 7.0)
        c = (15.0, 20.0)

        # 1. Nao negatividade e 2. Reflexividade
        assert distancia_euclidiana(a, a) == 0.0
        assert distancia_euclidiana(a, b) > 0.0

        # 3. Simetria
        assert math.isclose(distancia_euclidiana(a, b), distancia_euclidiana(b, a))

        # 4. Desigualdade triangular
        assert distancia_euclidiana(a, b) + distancia_euclidiana(b, c) >= distancia_euclidiana(a, c)


class TestVerticesEArestas:
    def test_adicionar_e_consultar_vertices(self) -> None:
        g = Grafo()
        g.adicionar_vertice(0, (5.0, 5.0))
        g.adicionar_vertice(1, (95.0, 95.0))

        assert g.num_vertices == 2
        assert len(g) == 2
        assert 0 in g and 1 in g and 2 not in g
        assert g.possui_vertice(0) is True
        assert g.coordenada(0) == (5.0, 5.0)
        assert g.vertices() == [0, 1]

        with pytest.raises(ValueError):
            g.adicionar_vertice(0, (10.0, 10.0))

        with pytest.raises(KeyError):
            g.coordenada(99)

    def test_aresta_nao_direcionada_com_peso_euclidiano_automatico(self) -> None:
        g = Grafo()
        g.adicionar_vertice(0, (0.0, 0.0))
        g.adicionar_vertice(1, (3.0, 4.0))

        criou = g.adicionar_aresta(0, 1)
        assert criou is True
        assert g.num_arestas == 1

        # Simetria obrigatoria (nao direcionado)
        assert g.possui_aresta(0, 1) is True
        assert g.possui_aresta(1, 0) is True
        assert math.isclose(g.peso_aresta(0, 1) or 0.0, 5.0)
        assert math.isclose(g.peso_aresta(1, 0) or 0.0, 5.0)
        assert g.vizinhos(0) == [(1, 5.0)]
        assert g.vizinhos(1) == [(0, 5.0)]

    def test_evita_arestas_duplicadas_em_ambos_sentidos(self) -> None:
        g = Grafo()
        g.adicionar_vertice(0, (0.0, 0.0))
        g.adicionar_vertice(1, (10.0, 0.0))

        assert g.adicionar_aresta(0, 1) is True
        assert g.adicionar_aresta(0, 1) is False
        assert g.adicionar_aresta(1, 0) is False
        assert g.num_arestas == 1
        assert len(g.vizinhos(0)) == 1
        assert len(g.vizinhos(1)) == 1

    def test_rejeita_laco_peso_negativo_e_vertice_inexistente(self) -> None:
        g = Grafo()
        g.adicionar_vertice(0, (0.0, 0.0))
        g.adicionar_vertice(1, (1.0, 1.0))

        with pytest.raises(ValueError):
            g.adicionar_aresta(0, 0)

        with pytest.raises(ValueError):
            g.adicionar_aresta(0, 1, peso=-2.0)

        with pytest.raises(KeyError):
            g.adicionar_aresta(0, 99)

    def test_remover_aresta_simetricamente(self) -> None:
        g = Grafo()
        g.adicionar_vertice(0, (0.0, 0.0))
        g.adicionar_vertice(1, (3.0, 4.0))
        g.adicionar_aresta(0, 1)

        assert g.remover_aresta(1, 0) is True
        assert g.remover_aresta(0, 1) is False
        assert g.num_arestas == 0
        assert g.possui_aresta(0, 1) is False
        assert g.possui_aresta(1, 0) is False
        assert g.vizinhos(0) == []
        assert g.vizinhos(1) == []


class TestMetricasECaminhos:
    def test_exemplo_da_aula_4_vertices_e_lema_aperto_de_maos(self) -> None:
        """Valida o exemplo da Aula 2: 0-1 (4.0), 0-2 (7.5), 1-3 (2.5)."""
        g = Grafo()
        for vid, coord in [(0, (0, 0)), (1, (4, 0)), (2, (0, 7.5)), (3, (6.5, 0))]:
            g.adicionar_vertice(vid, coord)

        g.adicionar_aresta(0, 1, peso=4.0)
        g.adicionar_aresta(0, 2, peso=7.5)
        g.adicionar_aresta(1, 3, peso=2.5)

        # Nao existe voo direto 0 -> 3, mas existe caminho 0 -> 1 -> 3 com custo 6.5
        assert g.possui_aresta(0, 3) is False
        assert g.peso_aresta(0, 3) is None
        assert math.isclose(g.custo_caminho([0, 1, 3]), 6.5)

        with pytest.raises(ValueError):
            g.custo_caminho([0, 3])

        # Lema do Aperto de Maos: soma dos graus == 2 * |E|
        soma_graus = sum(g.grau(v) for v in g.vertices())
        assert soma_graus == 2 * g.num_arestas == 6
        assert math.isclose(g.grau_medio(), 1.5)

        # Enumeracao unica de arestas (u < v)
        assert sorted(g.arestas()) == [(0, 1, 4.0), (0, 2, 7.5), (1, 3, 2.5)]

    def test_densidade_grafo_vazio_e_completo_k4(self) -> None:
        g_vazio = Grafo()
        assert g_vazio.grau_medio() == 0.0
        assert g_vazio.densidade() == 0.0

        k4 = Grafo()
        for i in range(4):
            k4.adicionar_vertice(i, (float(i), 0.0))
        for i in range(4):
            for j in range(i + 1, 4):
                k4.adicionar_aresta(i, j, peso=1.0)

        assert k4.num_arestas == 6
        assert math.isclose(k4.grau_medio(), 3.0)
        assert math.isclose(k4.densidade(), 1.0)

    def test_formatacao_secao_11_e_copia_defensiva(self) -> None:
        g = Grafo()
        g.adicionar_vertice(0, (0.0, 0.0))
        g.adicionar_vertice(3, (10.5, 0.0))
        g.adicionar_vertice(7, (0.0, 14.2))
        g.adicionar_aresta(0, 3, peso=10.5)
        g.adicionar_aresta(0, 7, peso=14.2)

        texto = g.formatar_lista_adjacencia(limite_vertices=1)
        assert texto == "0 -> (3, 10.50), (7, 14.20)"

        # Alterar a copia retornada por vizinhos() nao deve corromper o grafo interno
        copia = g.vizinhos(0)
        copia.clear()
        assert len(g.vizinhos(0)) == 2
