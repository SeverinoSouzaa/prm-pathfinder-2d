"""Modulo de algoritmos de busca em grafos: BFS, DFS e Dijkstra.

Implementa do zero, em Python puro (apenas biblioteca padrao), os algoritmos
de Busca em Largura (BFS), Busca em Profundidade (DFS iterativa), Algoritmo
de Dijkstra (desafio opcional — Secao 25), reconstrucao de caminhos por
predecessores e contagem de componentes conexos.

Referencias base:
- Especificacao do TP II de AED II (UFAM/ICET), Secoes 12, 13, 14, 16, 21 e 25.
- Cormen, T. H. et al. (3a ed.). Algoritmos: Teoria e Pratica, Caps. 22.2, 22.3 e 24.3.
- Szwarcfiter, J. L. (2018). Teoria Computacional de Grafos, Caps. 4.3, 4.7, 4.11, 7.3 e 7.9.
- LaValle, S. M. (2006). Planning Algorithms, Cap. 2 (Secao 2.2 — Forward Search).
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import heapq
import math
import time

from grafo import Grafo


@dataclass
class ResultadoBusca:
    """Agrupa todas as metricas produzidas por uma execucao de busca no grafo.

    Atributos:
        algoritmo: Nome do algoritmo executado ("BFS", "DFS" ou "Dijkstra").
        encontrou_caminho: Indica se o objetivo G foi alcancado a partir de S.
        ordem_visita: Sequencia exata dos vertices visitados durante a exploracao.
        caminho: Sequencia de vertices [S, ..., G] (vazia se nao houver caminho).
        distancia_total: Soma dos pesos euclidianos do caminho (None se nao achou).
        tempo_execucao: Tempo de execucao da busca em segundos.
    """

    algoritmo: str
    encontrou_caminho: bool
    ordem_visita: list[int]
    caminho: list[int]
    distancia_total: float | None
    tempo_execucao: float

    @property
    def vertices_visitados(self) -> int:
        """Quantidade total de vertices visitados durante a busca."""
        return len(self.ordem_visita)

    @property
    def num_vertices_caminho(self) -> int:
        """Quantidade de vertices que compoem o caminho encontrado."""
        return len(self.caminho)

    @property
    def num_arestas_caminho(self) -> int:
        """Quantidade de arestas (saltos) no caminho encontrado."""
        return max(0, len(self.caminho) - 1)

    def resumo(self) -> dict[str, object]:
        """Retorna um dicionario resumido pronto para tabelas e exportacao."""
        return {
            "algoritmo": self.algoritmo,
            "encontrou_caminho": self.encontrou_caminho,
            "vertices_visitados": self.vertices_visitados,
            "num_vertices_caminho": self.num_vertices_caminho,
            "num_arestas_caminho": self.num_arestas_caminho,
            "distancia_total": (
                round(self.distancia_total, 4)
                if self.distancia_total is not None
                else None
            ),
            "tempo_execucao_s": round(self.tempo_execucao, 6),
        }


def reconstruir_caminho(
    predecessores: dict[int, int | None],
    inicio: int,
    objetivo: int,
) -> list[int]:
    """Reconstroi o caminho [inicio, ..., objetivo] usando a relacao de predecessores.

    Args:
        predecessores: Mapa vertice -> vertice pai que o descobriu na busca.
        inicio: Identificador do vertice de origem S.
        objetivo: Identificador do vertice destino G.

    Returns:
        Lista ordenada de vertices de inicio ate objetivo, ou lista vazia se
        objetivo nao estiver alcancavel no mapa de predecessores.
    """
    if objetivo not in predecessores:
        return []

    caminho_reverso: list[int] = []
    atual: int | None = objetivo
    vistos: set[int] = set()

    while atual is not None:
        if atual in vistos:
            raise RuntimeError("Ciclo detectado na arvore de predecessores.")
        vistos.add(atual)
        caminho_reverso.append(atual)
        if atual == inicio:
            caminho_reverso.reverse()
            return caminho_reverso
        atual = predecessores.get(atual)

    return []


def _validar_extremidades(grafo: Grafo, inicio: int, objetivo: int) -> None:
    """Garante que os vertices inicio e objetivo existem no grafo."""
    if not grafo.possui_vertice(inicio):
        raise KeyError(f"Vertice inicial {inicio} nao encontrado no grafo.")
    if not grafo.possui_vertice(objetivo):
        raise KeyError(f"Vertice objetivo {objetivo} nao encontrado no grafo.")


def busca_largura(
    grafo: Grafo,
    inicio: int,
    objetivo: int,
) -> ResultadoBusca:
    """Executa a Busca em Largura (BFS) utilizando uma fila FIFO (deque).

    Explora o grafo em camadas crescentes de saltos a partir de inicio,
    garantindo encontrar um caminho com o menor numero de arestas possivel
    caso objetivo seja alcancavel (Cormen, Cap. 22.2; Szwarcfiter, Secao 4.7).
    """
    _validar_extremidades(grafo, inicio, objetivo)
    t0 = time.perf_counter()

    fila: deque[int] = deque([inicio])
    descobertos: set[int] = {inicio}
    predecessores: dict[int, int | None] = {inicio: None}
    ordem_visita: list[int] = []

    encontrou = False
    while fila:
        atual = fila.popleft()
        ordem_visita.append(atual)

        if atual == objetivo:
            encontrou = True
            break

        for vizinho, _ in grafo.vizinhos(atual):
            if vizinho not in descobertos:
                descobertos.add(vizinho)
                predecessores[vizinho] = atual
                fila.append(vizinho)

    caminho = reconstruir_caminho(predecessores, inicio, objetivo) if encontrou else []
    distancia_total = grafo.custo_caminho(caminho) if encontrou else None
    tempo_execucao = time.perf_counter() - t0

    return ResultadoBusca(
        algoritmo="BFS",
        encontrou_caminho=encontrou,
        ordem_visita=ordem_visita,
        caminho=caminho,
        distancia_total=distancia_total,
        tempo_execucao=tempo_execucao,
    )


def busca_profundidade(
    grafo: Grafo,
    inicio: int,
    objetivo: int,
) -> ResultadoBusca:
    """Executa a Busca em Profundidade (DFS) iterativa utilizando uma pilha LIFO.

    Explora o mais fundo possivel ao longo de cada ramo antes de retroceder
    (backtracking). Os vizinhos sao empilhados em ordem reversa para preservar
    a mesma ordem natural de exploracao da DFS recursiva classica, evitando
    limites de recursao em grafos grandes (Cormen, Cap. 22.3; Szwarcfiter, 4.3).
    """
    _validar_extremidades(grafo, inicio, objetivo)
    t0 = time.perf_counter()

    pilha: list[tuple[int, int | None]] = [(inicio, None)]
    visitados: set[int] = set()
    predecessores: dict[int, int | None] = {}
    ordem_visita: list[int] = []

    encontrou = False
    while pilha:
        atual, pai = pilha.pop()
        if atual in visitados:
            continue

        visitados.add(atual)
        predecessores[atual] = pai
        ordem_visita.append(atual)

        if atual == objetivo:
            encontrou = True
            break

        for vizinho, _ in reversed(grafo.vizinhos(atual)):
            if vizinho not in visitados:
                pilha.append((vizinho, atual))

    caminho = reconstruir_caminho(predecessores, inicio, objetivo) if encontrou else []
    distancia_total = grafo.custo_caminho(caminho) if encontrou else None
    tempo_execucao = time.perf_counter() - t0

    return ResultadoBusca(
        algoritmo="DFS",
        encontrou_caminho=encontrou,
        ordem_visita=ordem_visita,
        caminho=caminho,
        distancia_total=distancia_total,
        tempo_execucao=tempo_execucao,
    )


def busca_dijkstra(
    grafo: Grafo,
    inicio: int,
    objetivo: int,
) -> ResultadoBusca:
    """Executa o Algoritmo de Dijkstra com fila de prioridade minima (Min-Heap).

    Considera os pesos euclidianos (nao negativos) das arestas e realiza
    relaxamento sistematico, garantindo encontrar o caminho de menor distancia
    geometrica total entre inicio e objetivo (Cormen, Cap. 24.3; Szwarcfiter, 7.3).
    """
    _validar_extremidades(grafo, inicio, objetivo)
    t0 = time.perf_counter()

    distancias: dict[int, float] = {inicio: 0.0}
    predecessores: dict[int, int | None] = {inicio: None}
    finalizados: set[int] = set()
    fila_prioridade: list[tuple[float, int]] = [(0.0, inicio)]
    ordem_visita: list[int] = []

    encontrou = False
    while fila_prioridade:
        dist_atual, atual = heapq.heappop(fila_prioridade)
        if atual in finalizados:
            continue

        finalizados.add(atual)
        ordem_visita.append(atual)

        if atual == objetivo:
            encontrou = True
            break

        for vizinho, peso in grafo.vizinhos(atual):
            if vizinho in finalizados:
                continue
            nova_distancia = dist_atual + peso
            if nova_distancia < distancias.get(vizinho, math.inf):
                distancias[vizinho] = nova_distancia
                predecessores[vizinho] = atual
                heapq.heappush(fila_prioridade, (nova_distancia, vizinho))

    caminho = reconstruir_caminho(predecessores, inicio, objetivo) if encontrou else []
    distancia_total = grafo.custo_caminho(caminho) if encontrou else None
    tempo_execucao = time.perf_counter() - t0

    return ResultadoBusca(
        algoritmo="Dijkstra",
        encontrou_caminho=encontrou,
        ordem_visita=ordem_visita,
        caminho=caminho,
        distancia_total=distancia_total,
        tempo_execucao=tempo_execucao,
    )


def executar_todas_buscas(
    grafo: Grafo,
    inicio: int,
    objetivo: int,
) -> dict[str, ResultadoBusca]:
    """Executa BFS, DFS e Dijkstra sobre exatamente o mesmo grafo."""
    return {
        "BFS": busca_largura(grafo, inicio, objetivo),
        "DFS": busca_profundidade(grafo, inicio, objetivo),
        "Dijkstra": busca_dijkstra(grafo, inicio, objetivo),
    }


def contar_componentes_conexos(grafo: Grafo) -> int:
    """Conta a quantidade de componentes conexos do grafo usando BFS.

    Metrica estrutural classica de conectividade: um grafo totalmente conectado
    possui exatamente 1 componente conexo; valores maiores indicam 'ilhas'
    desconectadas (ex.: quando k e muito pequeno).
    """
    visitados: set[int] = set()
    componentes = 0

    for vertice in grafo.vertices():
        if vertice in visitados:
            continue
        componentes += 1
        fila: deque[int] = deque([vertice])
        visitados.add(vertice)

        while fila:
            atual = fila.popleft()
            for vizinho, _ in grafo.vizinhos(atual):
                if vizinho not in visitados:
                    visitados.add(vizinho)
                    fila.append(vizinho)

    return componentes
