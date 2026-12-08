"""Modulo de construcao do Probabilistic Roadmap (PRM) simplificado.

Integra o ambiente 2D (mapa.py) e a estrutura de grafo ponderado por
Lista de Adjacencia (grafo.py) para discretizar o espaco livre C_free
em um grafo nao direcionado G = (V, E), composto por S, G e N amostras
aleatorias livres conectadas aos seus k vizinhos mais proximos sem colisao.

Referencias base:
- Especificacao do TP II de AED II (UFAM/ICET), Secoes 7, 8, 9, 10, 16 e 21.
- Kavraki, L. E. et al. (1996). Probabilistic Roadmaps for Path Planning
  in High-Dimensional Configuration Spaces (IEEE TRA).
- LaValle, S. M. (2006). Planning Algorithms, Cap. 5 (Secao 5.6, Fig. 5.25).
- Geraerts, R.; Overmars, M. H. (2004). A Comparative Study of PRM Planners.
- Karaman, S.; Frazzoli, E. (2011). Sampling-based Algorithms for Optimal
  Motion Planning (IJRR).
"""

from __future__ import annotations

from dataclasses import dataclass
import random
import time

from grafo import Grafo, Ponto, distancia_euclidiana
from mapa import Mapa

ID_INICIO = 0
ID_OBJETIVO = 1
OFFSET_SUBSEED_PRM = 1000


def derivar_seed_prm(seed_mapa: int | None) -> int:
    """Deriva uma sub-seed deterministica para o PRM independente da seed do mapa.

    Garante que o usuario informe apenas uma seed mestre (ex.: 102) para
    reproduzir 100% do experimento, mantendo o fluxo pseudoaleatorio da
    amostragem de pontos (1102) estatisticamente desacoplado do fluxo que
    gerou os obstaculos (102).
    """
    base = 102 if seed_mapa is None else seed_mapa
    return base + OFFSET_SUBSEED_PRM


@dataclass
class ResultadoPRM:
    """Agrupa o grafo PRM construido e suas metricas de construcao.

    Atributos:
        grafo: Grafo nao direcionado ponderado representando o roadmap.
        id_inicio: Identificador do vertice correspondente a S (padrao 0).
        id_objetivo: Identificador do vertice correspondente a G (padrao 1).
        num_amostras: Quantidade N de amostras aleatorias livres inseridas.
        k: Numero de vizinhos mais proximos considerados por vertice.
        seed: Semente usada na amostragem pseudoaleatoria dos pontos.
        amostras_rejeitadas: Pontos sorteados descartados por colidirem com obstaculos.
        conexoes_testadas: Quantidade de pares unicos verificados quanto a colisao.
        conexoes_bloqueadas: Quantidade de pares unicos rejeitados por colisao.
        tempo_construcao: Tempo total de construcao do roadmap em segundos.
    """

    grafo: Grafo
    id_inicio: int
    id_objetivo: int
    num_amostras: int
    k: int
    seed: int
    amostras_rejeitadas: int
    conexoes_testadas: int
    conexoes_bloqueadas: int
    tempo_construcao: float

    @property
    def taxa_rejeicao_amostras(self) -> float:
        """Fracao de pontos sorteados que colidiram com obstaculos."""
        total_sorteios = self.num_amostras + self.amostras_rejeitadas
        if total_sorteios == 0:
            return 0.0
        return self.amostras_rejeitadas / total_sorteios

    @property
    def taxa_colisao_arestas(self) -> float:
        """Fracao de conexoes candidatas bloqueadas por obstaculos."""
        if self.conexoes_testadas == 0:
            return 0.0
        return self.conexoes_bloqueadas / self.conexoes_testadas

    def resumo(self) -> dict[str, float | int]:
        """Retorna um dicionario consolidado com metricas do PRM e do grafo."""
        return {
            "num_amostras": self.num_amostras,
            "k": self.k,
            "seed": self.seed,
            "num_vertices": self.grafo.num_vertices,
            "num_arestas": self.grafo.num_arestas,
            "grau_medio": round(self.grafo.grau_medio(), 4),
            "densidade": round(self.grafo.densidade(), 6),
            "amostras_rejeitadas": self.amostras_rejeitadas,
            "taxa_rejeicao_amostras": round(self.taxa_rejeicao_amostras, 4),
            "conexoes_testadas": self.conexoes_testadas,
            "conexoes_bloqueadas": self.conexoes_bloqueadas,
            "taxa_colisao_arestas": round(self.taxa_colisao_arestas, 4),
            "tempo_construcao_s": round(self.tempo_construcao, 6),
        }


def amostrar_pontos_livres(
    mapa: Mapa,
    num_amostras: int,
    rng: random.Random,
    max_tentativas_por_amostra: int = 1000,
) -> tuple[list[Ponto], int]:
    """Sorteia exatamente N pontos uniformemente no espaco livre C_free.

    Segue o algoritmo basico de construcao de roadmaps (LaValle, 2006, Fig. 5.25):
    pontos sorteados dentro de obstaculos sao descartados sem incrementar a
    contagem de amostras aceitas.

    Args:
        mapa: Ambiente 2D que atua como caixa-preta de deteccao de colisao.
        num_amostras: Quantidade N de pontos livres desejados (>= 0).
        rng: Gerador pseudoaleatorio isolado.
        max_tentativas_por_amostra: Limite de seguranca contra mapas sem espaco livre.

    Returns:
        Tupla (pontos_livres, amostras_rejeitadas).

    Raises:
        ValueError: Se num_amostras < 0 ou max_tentativas_por_amostra <= 0.
        RuntimeError: Se o limite de tentativas for excedido antes de coletar N pontos.
    """
    if num_amostras < 0:
        raise ValueError("A quantidade de amostras N nao pode ser negativa.")
    if max_tentativas_por_amostra <= 0:
        raise ValueError("O limite de tentativas por amostra deve ser positivo.")

    pontos_livres: list[Ponto] = []
    amostras_rejeitadas = 0
    limite_total = max(1, num_amostras) * max_tentativas_por_amostra
    tentativas = 0

    while len(pontos_livres) < num_amostras:
        if tentativas >= limite_total:
            raise RuntimeError(
                f"Nao foi possivel amostrar {num_amostras} pontos livres "
                f"dentro do limite de {limite_total} tentativas."
            )
        tentativas += 1

        px = rng.uniform(0.0, mapa.largura)
        py = rng.uniform(0.0, mapa.altura)
        candidato = (px, py)

        if mapa.ponto_livre(candidato):
            pontos_livres.append(candidato)
        else:
            amostras_rejeitadas += 1

    return pontos_livres, amostras_rejeitadas


def encontrar_k_vizinhos_mais_proximos(
    grafo: Grafo,
    vertice_id: int,
    k: int,
) -> list[tuple[int, float]]:
    """Encontra os k vertices mais proximos de vertice_id pela distancia euclidiana.

    Implementacao propria em Python puro (sem KDTree de bibliotecas externas),
    ordenando os candidatos em ordem crescente de distancia com desempate
    deterministico pelo identificador do vertice (LaValle, 2006, Secao 5.6.1).

    Args:
        grafo: Grafo contendo os vertices ja cadastrados.
        vertice_id: Vertice de referencia.
        k: Quantidade maxima de vizinhos mais proximos a retornar (>= 0).

    Returns:
        Lista com ate k tuplas (vizinho_id, distancia_euclidiana).
    """
    if k < 0:
        raise ValueError("O parametro k nao pode ser negativo.")
    if not grafo.possui_vertice(vertice_id):
        raise KeyError(f"Vertice {vertice_id} nao encontrado no grafo.")
    if k == 0:
        return []

    coord_origem = grafo.coordenada(vertice_id)
    distancias: list[tuple[float, int]] = []

    for outro_id in grafo.vertices():
        if outro_id == vertice_id:
            continue
        dist = distancia_euclidiana(coord_origem, grafo.coordenada(outro_id))
        distancias.append((dist, outro_id))

    distancias.sort(key=lambda item: (item[0], item[1]))
    return [(viz_id, dist) for dist, viz_id in distancias[:k]]


def construir_prm(
    mapa: Mapa,
    num_amostras: int = 100,
    k: int = 5,
    seed: int | None = None,
    passo_colisao: float = 0.5,
) -> ResultadoPRM:
    """Constroi o grafo do Probabilistic Roadmap (PRM) simplificado sobre o mapa.

    Etapas executadas:
        1. Cadastra S (id=0), G (id=1) e N amostras aleatorias livres (ids 2..N+1),
           resultando em |V| = N + 2 vertices.
        2. Para cada vertice, identifica seus k vizinhos mais proximos via
           distancia euclidiana.
        3. Para cada par unico candidato, testa colisao do segmento reto em mapa.py
           (P(alpha) = A + alpha*(B - A) + reforco exato contra corte de quina).
           Se livre, adiciona aresta nao direcionada com peso igual a distancia
           euclidiana no grafo.

    Args:
        mapa: Ambiente 2D validado com inicio S, objetivo G e obstaculos.
        num_amostras: Quantidade N de amostras aleatorias livres (padrao 100).
        k: Numero de vizinhos mais proximos por vertice (padrao 5).
        seed: Semente para reproducao da amostragem do PRM. Se None (padrao),
            deriva deterministicamente de mapa.seed (mapa.seed + 1000) para
            evitar correlacao com a sequencia que gerou os obstaculos.
        passo_colisao: Passo maximo ao longo do segmento na checagem de colisao.

    Returns:
        ResultadoPRM contendo o grafo construido e metricas de execucao.
    """
    if num_amostras < 0:
        raise ValueError("A quantidade de amostras N nao pode ser negativa.")
    if k < 0:
        raise ValueError("O parametro k nao pode ser negativo.")
    if passo_colisao <= 0:
        raise ValueError("O passo de verificacao de colisao deve ser positivo.")
    if not mapa.ponto_livre(mapa.inicio):
        raise ValueError(f"Posicao inicial S={mapa.inicio} esta em colisao.")
    if not mapa.ponto_livre(mapa.objetivo):
        raise ValueError(f"Posicao objetivo G={mapa.objetivo} esta em colisao.")

    inicio_tempo = time.perf_counter()

    seed_efetiva = derivar_seed_prm(mapa.seed) if seed is None else seed
    rng = random.Random(seed_efetiva)
    grafo = Grafo()

    # Passo 1: inserir S, G e N amostras livres (|V| = N + 2)
    grafo.adicionar_vertice(ID_INICIO, mapa.inicio)
    grafo.adicionar_vertice(ID_OBJETIVO, mapa.objetivo)

    pontos_livres, amostras_rejeitadas = amostrar_pontos_livres(
        mapa=mapa,
        num_amostras=num_amostras,
        rng=rng,
    )
    for indice, ponto in enumerate(pontos_livres, start=2):
        grafo.adicionar_vertice(indice, ponto)

    # Passos 2 e 3: k-vizinhos mais proximos + verificacao de colisao sem retrabalho
    pares_testados: set[tuple[int, int]] = set()
    conexoes_testadas = 0
    conexoes_bloqueadas = 0

    for vertice_id in grafo.vertices():
        coord_u = grafo.coordenada(vertice_id)
        vizinhos_proximos = encontrar_k_vizinhos_mais_proximos(grafo, vertice_id, k)

        for vizinho_id, distancia in vizinhos_proximos:
            par = (
                (vertice_id, vizinho_id)
                if vertice_id < vizinho_id
                else (vizinho_id, vertice_id)
            )
            if par in pares_testados:
                continue
            pares_testados.add(par)
            conexoes_testadas += 1

            coord_v = grafo.coordenada(vizinho_id)
            if mapa.segmento_livre(coord_u, coord_v, passo=passo_colisao):
                grafo.adicionar_aresta(vertice_id, vizinho_id, peso=distancia)
            else:
                conexoes_bloqueadas += 1

    tempo_construcao = time.perf_counter() - inicio_tempo

    return ResultadoPRM(
        grafo=grafo,
        id_inicio=ID_INICIO,
        id_objetivo=ID_OBJETIVO,
        num_amostras=num_amostras,
        k=k,
        seed=seed_efetiva,
        amostras_rejeitadas=amostras_rejeitadas,
        conexoes_testadas=conexoes_testadas,
        conexoes_bloqueadas=conexoes_bloqueadas,
        tempo_construcao=tempo_construcao,
    )
