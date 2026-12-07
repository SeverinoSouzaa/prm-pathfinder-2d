"""Testes unitarios e de invariantes para o modulo mapa.py."""

import random
import pytest

from mapa import Mapa, Obstaculo, gerar_mapa


class TestObstaculo:
    def test_exemplo_especificacao_secao_4(self) -> None:
        """Valida o exemplo exato da Secao 4 do TP II: x=30, y=40, l=15, a=10."""
        obs = Obstaculo(x=30.0, y=40.0, largura=15.0, altura=10.0)
        assert obs.x_max == 45.0
        assert obs.y_max == 50.0
        assert obs.area == 150.0

        # Interior e bordas (inclusivas: 30 <= x <= 45 e 40 <= y <= 50)
        assert obs.contem_ponto((35.0, 45.0)) is True
        assert obs.contem_ponto((30.0, 40.0)) is True
        assert obs.contem_ponto((45.0, 50.0)) is True

        # Pontos externos
        assert obs.contem_ponto((29.99, 45.0)) is False
        assert obs.contem_ponto((45.01, 45.0)) is False
        assert obs.contem_ponto((35.0, 39.99)) is False
        assert obs.contem_ponto((35.0, 50.01)) is False

    def test_dimensoes_invalidas(self) -> None:
        with pytest.raises(ValueError):
            Obstaculo(x=10.0, y=10.0, largura=0.0, altura=10.0)
        with pytest.raises(ValueError):
            Obstaculo(x=10.0, y=10.0, largura=10.0, altura=-5.0)

    def test_para_dict(self) -> None:
        obs = Obstaculo(x=30.0, y=40.0, largura=15.0, altura=10.0)
        assert obs.para_dict() == {
            "x": 30.0,
            "y": 40.0,
            "largura": 15.0,
            "altura": 10.0,
        }


class TestColisaoESegmento:
    def test_ponto_livre_e_limites(self) -> None:
        obs = Obstaculo(x=40.0, y=40.0, largura=20.0, altura=20.0)
        mapa = Mapa(obstaculos=[obs])

        assert mapa.ponto_livre((5.0, 5.0)) is True
        assert mapa.ponto_livre((0.0, 0.0)) is True
        assert mapa.ponto_livre((100.0, 100.0)) is True
        assert mapa.ponto_livre((50.0, 50.0)) is False
        assert mapa.ponto_livre((-1.0, 50.0)) is False
        assert mapa.ponto_livre((101.0, 50.0)) is False

    def test_segmento_livre_e_bloqueado(self) -> None:
        obs = Obstaculo(x=40.0, y=40.0, largura=10.0, altura=20.0)
        mapa = Mapa(obstaculos=[obs])

        # Atravessa o obstaculo horizontalmente (deve detectar colisao)
        assert mapa.segmento_livre((10.0, 50.0), (90.0, 50.0)) is False
        # Passa abaixo do obstaculo (deve ser livre)
        assert mapa.segmento_livre((10.0, 20.0), (90.0, 20.0)) is True
        # Passa acima do obstaculo (deve ser livre)
        assert mapa.segmento_livre((10.0, 80.0), (90.0, 80.0)) is True

    def test_segmento_longo_nao_pula_obstaculo_minimo(self) -> None:
        """Garante que um segmento longo (90 unidades) nao salta uma caixa de largura 8."""
        obs = Obstaculo(x=46.0, y=0.0, largura=8.0, altura=100.0)
        mapa = Mapa(obstaculos=[obs])
        assert mapa.segmento_livre((5.0, 50.0), (95.0, 50.0), passo=0.5) is False

    def test_verificacao_exata_bloqueia_corte_de_quina_menor_que_passo(self) -> None:
        """Garante que uma linha diagonal beliscando uma quina (< 0.5) e detectada."""
        obs = Obstaculo(x=10.0, y=10.0, largura=10.0, altura=10.0)
        mapa = Mapa(obstaculos=[obs])

        # Reta diagonal passando por (10.05, 10.05) -> corta a quina (10, 10) em ~0.14 unidade
        ponto_a = (9.0, 11.1)
        ponto_b = (11.1, 9.0)
        assert obs.intercepta_segmento(ponto_a, ponto_b) is True
        assert mapa.segmento_livre(ponto_a, ponto_b, passo=0.5, verificacao_exata=True) is False

        # Reta paralela passando claramente fora da quina continua livre
        assert mapa.segmento_livre((9.0, 10.5), (10.5, 9.0), passo=0.5, verificacao_exata=True) is True

    def test_segmento_extremidades_e_degenerado(self) -> None:
        obs = Obstaculo(x=40.0, y=40.0, largura=10.0, altura=10.0)
        mapa = Mapa(obstaculos=[obs])

        assert mapa.segmento_livre((10.0, 10.0), (10.0, 10.0)) is True
        assert mapa.segmento_livre((45.0, 45.0), (45.0, 45.0)) is False
        assert mapa.segmento_livre((10.0, 10.0), (45.0, 45.0)) is False
        assert mapa.segmento_livre((10.0, 10.0), (105.0, 10.0)) is False

        with pytest.raises(ValueError):
            mapa.segmento_livre((5.0, 5.0), (10.0, 10.0), passo=0.0)


class TestValidacaoGrade:
    def test_mapa_com_passagem_e_valido(self) -> None:
        obs = Obstaculo(x=30.0, y=30.0, largura=40.0, altura=40.0)
        mapa = Mapa(obstaculos=[obs])
        assert mapa.validar_alcancabilidade() is True

    def test_mapa_com_muro_completo_e_invalido(self) -> None:
        """Um muro continuo de x=0 ate x=100 bloqueia totalmente S=(5,5) -> G=(95,95)."""
        muro = Obstaculo(x=0.0, y=45.0, largura=100.0, altura=10.0)
        mapa = Mapa(obstaculos=[muro])
        assert mapa.validar_alcancabilidade() is False

    def test_mapa_com_corredor_estreito_e_valido(self) -> None:
        """Dois muros deixando apenas um corredor de 3 unidades entre x=48 e x=51."""
        muro_esq = Obstaculo(x=0.0, y=45.0, largura=48.0, altura=10.0)
        muro_dir = Obstaculo(x=51.0, y=45.0, largura=49.0, altura=10.0)
        mapa = Mapa(obstaculos=[muro_esq, muro_dir])
        assert mapa.validar_alcancabilidade() is True

    def test_mapa_com_inicio_bloqueado_e_invalido(self) -> None:
        obs_em_s = Obstaculo(x=0.0, y=0.0, largura=10.0, altura=10.0)
        mapa = Mapa(obstaculos=[obs_em_s])
        assert mapa.validar_alcancabilidade() is False


class TestGerarMapa:
    def test_geracao_padrao_seed_101(self) -> None:
        mapa = gerar_mapa(seed=101)

        assert mapa.seed == 101
        assert mapa.largura == 100.0
        assert mapa.altura == 100.0
        assert mapa.inicio == (5.0, 5.0)
        assert mapa.objetivo == (95.0, 95.0)
        assert len(mapa.obstaculos) == 10
        assert mapa.tentativas_geracao >= 1
        assert mapa.validar_alcancabilidade() is True
        assert mapa.ponto_livre(mapa.inicio) is True
        assert mapa.ponto_livre(mapa.objetivo) is True

        for obs in mapa.obstaculos:
            assert 8.0 <= obs.largura <= 20.0
            assert 8.0 <= obs.altura <= 20.0
            assert 0.0 <= obs.x <= 100.0 - obs.largura
            assert 0.0 <= obs.y <= 100.0 - obs.altura
            assert not obs.contem_ponto(mapa.inicio)
            assert not obs.contem_ponto(mapa.objetivo)

    def test_reprodutibilidade_por_seed(self) -> None:
        mapa_a = gerar_mapa(seed=101)
        mapa_b = gerar_mapa(seed=101)
        mapa_c = gerar_mapa(seed=102)

        assert mapa_a.obstaculos == mapa_b.obstaculos
        assert mapa_a.tentativas_geracao == mapa_b.tentativas_geracao
        assert mapa_a.obstaculos != mapa_c.obstaculos

    def test_gerador_isolado_nao_altera_random_global(self) -> None:
        random.seed(999)
        esperado = random.random()

        random.seed(999)
        _ = gerar_mapa(seed=101)
        obtido = random.random()

        assert obtido == esperado

    def test_cinco_mapas_multi_seed_validos(self) -> None:
        """Garante prontidao para o protocolo experimental de 5 mapas (seeds 101..105)."""
        seeds = [101, 102, 103, 104, 105]
        mapas = [gerar_mapa(seed=s) for s in seeds]

        for s, m in zip(seeds, mapas):
            assert m.seed == s
            assert len(m.obstaculos) == 10
            assert m.validar_alcancabilidade() is True

        # Todos os 5 mapas devem ser distintos entre si
        assinaturas = {tuple(m.obstaculos) for m in mapas}
        assert len(assinaturas) == 5

    def test_descarte_e_incremento_tentativas_geracao(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Simula um primeiro mapa invalido e confirma descarte deterministico + tentativa=2."""
        chamadas = {"n": 0}
        validar_original = Mapa.validar_alcancabilidade

        def validar_forcando_descarte(self: Mapa, resolucao_grade: float = 1.0) -> bool:
            chamadas["n"] += 1
            if chamadas["n"] == 1:
                return False
            return validar_original(self, resolucao_grade=resolucao_grade)

        monkeypatch.setattr(Mapa, "validar_alcancabilidade", validar_forcando_descarte)
        mapa = gerar_mapa(seed=101)

        assert mapa.tentativas_geracao == 2
        assert chamadas["n"] == 2
        assert validar_original(mapa) is True
