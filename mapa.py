"""Modulo de representacao, geracao e validacao do ambiente 2D.

Responsavel pela modelagem do espaco de configuracoes C = [0, L] x [0, A],
obstaculos retangulares (AABB), testes de colisao de pontos e segmentos
(formulacao parametrica P(alpha) = A + alpha*(B - A)) e validacao de
alcancabilidade entre S e G por grade auxiliar (Busca em Largura / Flood Fill).

Referencias base:
- Especificacao do TP II de AED II (UFAM/ICET), Secoes 2 a 6 e Secao 9.
- LaValle, S. M. (2006). Planning Algorithms, Cap. 5 (Secoes 5.1 e 5.3.4).
- Geraerts, R.; Overmars, M. H. (2004). A Comparative Study of PRM Planners.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
import math
import random

Ponto = tuple[float, float]


@dataclass(frozen=True)
class Obstaculo:
    """Representa um obstaculo retangular alinhado aos eixos (AABB).

    Atributos:
        x: Coordenada x da borda esquerda do retangulo.
        y: Coordenada y da borda inferior do retangulo.
        largura: Dimensao horizontal do retangulo (> 0).
        altura: Dimensao vertical do retangulo (> 0).
    """

    x: float
    y: float
    largura: float
    altura: float

    def __post_init__(self) -> None:
        if self.largura <= 0 or self.altura <= 0:
            raise ValueError("Largura e altura do obstaculo devem ser positivas.")

    @property
    def x_max(self) -> float:
        """Coordenada x da borda direita do retangulo."""
        return self.x + self.largura

    @property
    def y_max(self) -> float:
        """Coordenada y da borda superior do retangulo."""
        return self.y + self.altura

    @property
    def area(self) -> float:
        """Area geometrica do retangulo."""
        return self.largura * self.altura

    def contem_ponto(self, ponto: Ponto) -> bool:
        """Verifica se um ponto (px, py) pertence ao interior ou borda do retangulo."""
        px, py = ponto
        return self.x <= px <= self.x_max and self.y <= py <= self.y_max

    def intercepta_segmento(self, ponto_a: Ponto, ponto_b: Ponto) -> bool:
        """Verifica analiticamente se o segmento P(alpha) = A + alpha*(B - A) corta o retangulo.

        Resolve exatamente a existencia de algum alpha em [0, 1] contido na
        regiao [x, x_max] x [y, y_max] (metodo parametrico de Liang-Barsky / Slab),
        eliminando erros de discretizacao em quinas estreitas (corner clipping).
        """
        x1, y1 = ponto_a
        dx = ponto_b[0] - x1
        dy = ponto_b[1] - y1

        alpha_min = 0.0
        alpha_max = 1.0

        for p, q in (
            (-dx, x1 - self.x),
            (dx, self.x_max - x1),
            (-dy, y1 - self.y),
            (dy, self.y_max - y1),
        ):
            if p == 0.0:
                if q < 0.0:
                    return False
            else:
                t = q / p
                if p < 0.0:
                    if t > alpha_max:
                        return False
                    if t > alpha_min:
                        alpha_min = t
                else:
                    if t < alpha_min:
                        return False
                    if t < alpha_max:
                        alpha_max = t

        return alpha_min <= alpha_max

    def para_dict(self) -> dict[str, float]:
        """Converte o obstaculo para dicionario serializavel."""
        return {
            "x": self.x,
            "y": self.y,
            "largura": self.largura,
            "altura": self.altura,
        }


@dataclass
class Mapa:
    """Representa o ambiente bidimensional continuo com obstaculos retangulares.

    Funciona como uma caixa-preta de geometria e deteccao de colisao
    desacoplada do planejador PRM e das buscas em grafos (LaValle, 2006).
    """

    largura: float = 100.0
    altura: float = 100.0
    inicio: Ponto = (5.0, 5.0)
    objetivo: Ponto = (95.0, 95.0)
    obstaculos: list[Obstaculo] = field(default_factory=list)
    seed: int | None = None
    tentativas_geracao: int = 1

    def __post_init__(self) -> None:
        if self.largura <= 0 or self.altura <= 0:
            raise ValueError("As dimensoes do mapa devem ser positivas.")
        if not self.esta_nos_limites(self.inicio):
            raise ValueError(f"Posicao inicial S={self.inicio} fora dos limites do mapa.")
        if not self.esta_nos_limites(self.objetivo):
            raise ValueError(f"Posicao objetivo G={self.objetivo} fora dos limites do mapa.")

    def esta_nos_limites(self, ponto: Ponto) -> bool:
        """Verifica se o ponto esta contido em [0, largura] x [0, altura]."""
        px, py = ponto
        return 0.0 <= px <= self.largura and 0.0 <= py <= self.altura

    def ponto_em_obstaculo(self, ponto: Ponto) -> bool:
        """Verifica se o ponto colide com algum obstaculo do mapa."""
        return any(obstaculo.contem_ponto(ponto) for obstaculo in self.obstaculos)

    def ponto_livre(self, ponto: Ponto) -> bool:
        """Retorna True se o ponto pertence ao espaco livre C_free."""
        return self.esta_nos_limites(ponto) and not self.ponto_em_obstaculo(ponto)

    def segmento_livre(
        self,
        ponto_a: Ponto,
        ponto_b: Ponto,
        passo: float = 0.5,
        verificacao_exata: bool = True,
    ) -> bool:
        """Verifica se o segmento reto entre A e B esta livre de colisoes.

        Utiliza a parametrizacao linear da Secao 9 do TP II:
            P(alpha) = A + alpha * (B - A),  0 <= alpha <= 1

        Alem da amostragem discreta com passo adaptativo (impedindo saltar
        obstaculos), quando verificacao_exata=True (padrao), confirma tambem
        por intersecao parametrica exata (Liang-Barsky) que o segmento nao
        belisca nenhuma quina de obstaculo em distancias menores que o passo.

        Args:
            ponto_a: Extremidade inicial A = (x1, y1).
            ponto_b: Extremidade final B = (x2, y2).
            passo: Distancia maxima entre amostras consecutivas ao longo
                do segmento (padrao 0.5, 16x menor que o menor obstaculo = 8).
            verificacao_exata: Se True, aplica reforco analitico exato contra
                cortes de quina (corner clipping).

        Returns:
            True se nenhum ponto do segmento colidir com obstaculos ou sair
            dos limites do ambiente; False caso contrario.
        """
        if passo <= 0:
            raise ValueError("O passo de verificacao de colisao deve ser positivo.")

        if not self.ponto_livre(ponto_a) or not self.ponto_livre(ponto_b):
            return False

        x1, y1 = ponto_a
        x2, y2 = ponto_b
        dx = x2 - x1
        dy = y2 - y1
        distancia = math.hypot(dx, dy)

        if distancia == 0.0:
            return True

        num_passos = max(1, math.ceil(distancia / passo))
        for i in range(1, num_passos):
            alpha = i / num_passos
            ponto_intermediario = (x1 + alpha * dx, y1 + alpha * dy)
            if not self.ponto_livre(ponto_intermediario):
                return False

        if verificacao_exata:
            if any(obs.intercepta_segmento(ponto_a, ponto_b) for obs in self.obstaculos):
                return False

        return True

    def _ponto_para_celula(
        self,
        ponto: Ponto,
        resolucao_grade: float,
        cols: int,
        linhas: int,
    ) -> tuple[int, int]:
        """Mapeia uma coordenada continua (x, y) para a celula discreta (c, l)."""
        coluna = min(cols - 1, max(0, int(ponto[0] / resolucao_grade)))
        linha = min(linhas - 1, max(0, int(ponto[1] / resolucao_grade)))
        return (coluna, linha)

    def construir_grade_ocupacao(self, resolucao_grade: float = 1.0) -> list[list[bool]]:
        """Constroi uma grade auxiliar booleana (True = livre, False = ocupado).

        Cada celula (c, l) e testada no seu ponto central:
            ((c + 0.5) * resolucao, (l + 0.5) * resolucao).
        """
        if resolucao_grade <= 0:
            raise ValueError("A resolucao da grade deve ser positiva.")

        cols = max(1, int(math.ceil(self.largura / resolucao_grade)))
        linhas = max(1, int(math.ceil(self.altura / resolucao_grade)))

        grade: list[list[bool]] = []
        for linha in range(linhas):
            cy = (linha + 0.5) * resolucao_grade
            linha_celulas: list[bool] = []
            for coluna in range(cols):
                cx = (coluna + 0.5) * resolucao_grade
                linha_celulas.append(self.ponto_livre((cx, cy)))
            grade.append(linha_celulas)

        return grade

    def validar_alcancabilidade(self, resolucao_grade: float = 1.0) -> bool:
        """Valida se existe caminho fisico livre entre S e G usando grade auxiliar.

        Executa uma Busca em Largura (Flood Fill) com vizinhanca-4 sobre a grade
        discretizada partindo da celula de S ate tentar alcancar a celula de G.
        """
        if not self.ponto_livre(self.inicio) or not self.ponto_livre(self.objetivo):
            return False

        grade = self.construir_grade_ocupacao(resolucao_grade=resolucao_grade)
        linhas = len(grade)
        cols = len(grade[0])

        celula_inicio = self._ponto_para_celula(self.inicio, resolucao_grade, cols, linhas)
        celula_objetivo = self._ponto_para_celula(self.objetivo, resolucao_grade, cols, linhas)

        # S e G ja foram validados como pontos livres; garantimos passagem
        # em suas celulas mesmo se estiverem proximos a uma borda de obstaculo.
        grade[celula_inicio[1]][celula_inicio[0]] = True
        grade[celula_objetivo[1]][celula_objetivo[0]] = True

        fila: deque[tuple[int, int]] = deque([celula_inicio])
        visitados: set[tuple[int, int]] = {celula_inicio}
        direcoes = ((1, 0), (-1, 0), (0, 1), (0, -1))

        while fila:
            col_atual, lin_atual = fila.popleft()
            if (col_atual, lin_atual) == celula_objetivo:
                return True

            for dc, dl in direcoes:
                nc = col_atual + dc
                nl = lin_atual + dl
                if 0 <= nc < cols and 0 <= nl < linhas:
                    vizinho = (nc, nl)
                    if vizinho not in visitados and grade[nl][nc]:
                        visitados.add(vizinho)
                        fila.append(vizinho)

        return False

    def taxa_ocupacao_aproximada(self, resolucao_grade: float = 1.0) -> float:
        """Estima a fracao da area do mapa ocupada por obstaculos (considerando sobreposicoes)."""
        grade = self.construir_grade_ocupacao(resolucao_grade=resolucao_grade)
        total_celulas = len(grade) * len(grade[0])
        celulas_ocupadas = sum(
            1 for linha in grade for livre in linha if not livre
        )
        return celulas_ocupadas / total_celulas

    def resumo(self) -> dict[str, object]:
        """Retorna um dicionario resumindo os metadados do mapa gerado."""
        return {
            "seed": self.seed,
            "dimensao": (self.largura, self.altura),
            "inicio": self.inicio,
            "objetivo": self.objetivo,
            "num_obstaculos": len(self.obstaculos),
            "tentativas_geracao": self.tentativas_geracao,
            "taxa_ocupacao_aprox": round(self.taxa_ocupacao_aproximada(), 4),
        }


def gerar_mapa(
    seed: int = 101,
    largura: float = 100.0,
    altura: float = 100.0,
    inicio: Ponto = (5.0, 5.0),
    objetivo: Ponto = (95.0, 95.0),
    num_obstaculos: int = 10,
    largura_min: float = 8.0,
    largura_max: float = 20.0,
    altura_min: float = 8.0,
    altura_max: float = 20.0,
    resolucao_grade: float = 1.0,
    max_tentativas_mapa: int = 100,
    max_tentativas_obstaculo: int = 1000,
) -> Mapa:
    """Gera automaticamente um mapa 2D reprodutivel e validado por grade.

    Utiliza um gerador pseudoaleatorio isolado (random.Random(seed)) para nao
    interferir no estado global. Caso um mapa sorteado nao possua caminho fisico
    entre S e G na validacao por grade, ele e descartado e o gerador continua
    a sequencia deterministica ate obter o primeiro mapa valido.

    Args:
        seed: Semente de reproducao dos obstaculos (padrao 101).
        largura: Largura do ambiente 2D (padrao 100.0).
        altura: Altura do ambiente 2D (padrao 100.0).
        inicio: Coordenada inicial S (padrao (5.0, 5.0)).
        objetivo: Coordenada objetivo G (padrao (95.0, 95.0)).
        num_obstaculos: Quantidade de obstaculos retangulares (padrao 10).
        largura_min: Largura minima de cada obstaculo (padrao 8.0).
        largura_max: Largura maxima de cada obstaculo (padrao 20.0).
        altura_min: Altura minima de cada obstaculo (padrao 8.0).
        altura_max: Altura maxima de cada obstaculo (padrao 20.0).
        resolucao_grade: Tamanho da celula da grade de validacao (padrao 1.0).
        max_tentativas_mapa: Limite maximo de descartes de mapas invalidos.
        max_tentativas_obstaculo: Limite de tentativas para posicionar cada caixa.

    Returns:
        Instancia validada de Mapa com caminho fisico garantido entre S e G.

    Raises:
        ValueError: Se os parametros de dimensao ou limites forem invalidos.
        RuntimeError: Se nao for possivel gerar um mapa valido no limite dado.
    """
    if num_obstaculos < 0:
        raise ValueError("A quantidade de obstaculos nao pode ser negativa.")
    if largura_min <= 0 or altura_min <= 0:
        raise ValueError("Largura e altura minimas dos obstaculos devem ser positivas.")
    if largura_min > largura_max or altura_min > altura_max:
        raise ValueError("Dimensoes minimas dos obstaculos nao podem exceder as maximas.")
    if largura_max > largura or altura_max > altura:
        raise ValueError("Dimensoes maximas dos obstaculos excedem o tamanho do mapa.")
    if max_tentativas_mapa <= 0 or max_tentativas_obstaculo <= 0:
        raise ValueError("Os limites de tentativas devem ser positivos.")

    rng = random.Random(seed)

    for tentativa in range(1, max_tentativas_mapa + 1):
        obstaculos: list[Obstaculo] = []

        for _ in range(num_obstaculos):
            obstaculo_valido: Obstaculo | None = None
            for _ in range(max_tentativas_obstaculo):
                obs_largura = round(rng.uniform(largura_min, largura_max), 2)
                obs_altura = round(rng.uniform(altura_min, altura_max), 2)
                obs_x = round(rng.uniform(0.0, largura - obs_largura), 2)
                obs_y = round(rng.uniform(0.0, altura - obs_altura), 2)

                candidato = Obstaculo(
                    x=obs_x,
                    y=obs_y,
                    largura=obs_largura,
                    altura=obs_altura,
                )

                if not candidato.contem_ponto(inicio) and not candidato.contem_ponto(objetivo):
                    obstaculo_valido = candidato
                    break

            if obstaculo_valido is None:
                raise RuntimeError(
                    "Nao foi possivel posicionar obstaculo sem cobrir S ou G."
                )

            obstaculos.append(obstaculo_valido)

        mapa_candidato = Mapa(
            largura=largura,
            altura=altura,
            inicio=inicio,
            objetivo=objetivo,
            obstaculos=obstaculos,
            seed=seed,
            tentativas_geracao=tentativa,
        )

        if mapa_candidato.validar_alcancabilidade(resolucao_grade=resolucao_grade):
            return mapa_candidato

    raise RuntimeError(
        f"Nao foi possivel gerar um mapa valido em {max_tentativas_mapa} tentativas "
        f"para seed={seed}."
    )
