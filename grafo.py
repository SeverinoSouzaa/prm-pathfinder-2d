"""Modulo de estrutura de dados de Grafo Nao Direcionado e Ponderado.

Implementa do zero, em Python puro (apenas biblioteca padrao), um grafo
simples, nao direcionado e ponderado utilizando Lista de Adjacencia dinamica,
com pesos euclidianos nas arestas e metricas estruturais para analise
experimental.

Referencias base:
- Especificacao do TP II de AED II (UFAM/ICET), Secoes 8, 10, 11, 16 e 21.
- Cormen, T. H. et al. (3a ed.). Algoritmos: Teoria e Pratica, Cap. 22.1.
- Szwarcfiter, J. L. (2018). Teoria Computacional de Grafos, Cap. 2 (2.2, 2.9, 2.10).
- Erickson, J. (2019). Algorithms, Cap. 5 (Adjacency Lists vs. Matrices).
- LaValle, S. M. (2006). Planning Algorithms, Cap. 5 (Secao 5.1.1 — Metrica L2).
"""

from __future__ import annotations

import math

Ponto = tuple[float, float]
Vizinho = tuple[int, float]


def distancia_euclidiana(ponto_a: Ponto, ponto_b: Ponto) -> float:
    """Calcula a distancia euclidiana (norma L2) entre dois pontos 2D.

    Formula:
        w(A, B) = sqrt((x2 - x1)^2 + (y2 - y1)^2)
    """
    return math.hypot(ponto_b[0] - ponto_a[0], ponto_b[1] - ponto_a[1])


class Grafo:
    """Grafo simples, nao direcionado e ponderado representado por Lista de Adjacencia.

    Armazenamento interno:
        - _vertices: mapeia id do vertice -> coordenada 2D (x, y).
        - _adjacencia: mapeia id do vertice -> lista de pares (vizinho_id, peso).

    Invariantes garantidos pela classe:
        1. Simetria (nao direcionado): se (v, w) esta em adj[u], entao (u, w) esta em adj[v].
        2. Grafo simples: nao permite lacos (u == v) nem arestas duplicadas entre (u, v).
        3. Pesos nao negativos: todo peso w >= 0 (requisito para caminhos minimos com Dijkstra).
        4. Consistencia de contagem: soma dos graus == 2 * num_arestas (Lema do Aperto de Maos).
    """

    def __init__(self) -> None:
        self._vertices: dict[int, Ponto] = {}
        self._adjacencia: dict[int, list[Vizinho]] = {}
        self._num_arestas: int = 0

    @property
    def num_vertices(self) -> int:
        """Retorna |V|, a quantidade total de vertices do grafo."""
        return len(self._vertices)

    @property
    def num_arestas(self) -> int:
        """Retorna |E|, a quantidade total de arestas nao direcionadas do grafo."""
        return self._num_arestas

    def __len__(self) -> int:
        return self.num_vertices

    def __contains__(self, vertice_id: int) -> bool:
        return vertice_id in self._vertices

    def adicionar_vertice(self, vertice_id: int, coordenada: Ponto) -> None:
        """Insere um novo vertice no grafo com sua coordenada 2D (x, y).

        Args:
            vertice_id: Identificador inteiro unico do vertice.
            coordenada: Tupla (x, y) da posicao do vertice no ambiente 2D.

        Raises:
            ValueError: Se o vertice_id ja estiver cadastrado no grafo.
        """
        if vertice_id in self._vertices:
            raise ValueError(f"Vertice {vertice_id} ja existe no grafo.")

        self._vertices[vertice_id] = (float(coordenada[0]), float(coordenada[1]))
        self._adjacencia[vertice_id] = []

    def possui_vertice(self, vertice_id: int) -> bool:
        """Verifica se um vertice existe no grafo."""
        return vertice_id in self._vertices

    def coordenada(self, vertice_id: int) -> Ponto:
        """Retorna a coordenada 2D (x, y) associada ao vertice."""
        if vertice_id not in self._vertices:
            raise KeyError(f"Vertice {vertice_id} nao encontrado no grafo.")
        return self._vertices[vertice_id]

    def vertices(self) -> list[int]:
        """Retorna a lista de identificadores de todos os vertices do grafo."""
        return list(self._vertices.keys())

    def possui_aresta(self, u: int, v: int) -> bool:
        """Verifica se existe aresta direta (adjacencia) entre u e v."""
        if u not in self._adjacencia or v not in self._adjacencia:
            return False
        return any(vizinho == v for vizinho, _ in self._adjacencia[u])

    def peso_aresta(self, u: int, v: int) -> float | None:
        """Retorna o peso da aresta direta (u, v), ou None se ela nao existir."""
        if u not in self._adjacencia or v not in self._adjacencia:
            return None
        for vizinho, peso in self._adjacencia[u]:
            if vizinho == v:
                return peso
        return None

    def adicionar_aresta(
        self,
        u: int,
        v: int,
        peso: float | None = None,
    ) -> bool:
        """Adiciona uma aresta nao direcionada entre u e v na Lista de Adjacencia.

        Se o peso nao for informado, calcula automaticamente a distancia
        euclidiana entre as coordenadas de u e v. Arestas duplicadas sao
        ignoradas (retornando False) para manter o grafo simples.

        Args:
            u: Identificador do primeiro vertice.
            v: Identificador do segundo vertice.
            peso: Peso nao negativo da aresta (opcional; padrao = distancia euclidiana).

        Returns:
            True se a aresta foi criada; False se ja existia.

        Raises:
            KeyError: Se u ou v nao existirem no grafo.
            ValueError: Se u == v (laco) ou se peso < 0.
        """
        if u not in self._vertices:
            raise KeyError(f"Vertice {u} nao encontrado no grafo.")
        if v not in self._vertices:
            raise KeyError(f"Vertice {v} nao encontrado no grafo.")
        if u == v:
            raise ValueError("Lacos (aresta de um vertice para ele mesmo) nao sao permitidos.")

        if self.possui_aresta(u, v):
            return False

        peso_final = (
            distancia_euclidiana(self._vertices[u], self._vertices[v])
            if peso is None
            else float(peso)
        )
        if peso_final < 0.0:
            raise ValueError("O peso da aresta nao pode ser negativo.")

        # Grafo nao direcionado: registra a ligacao nos dois sentidos.
        self._adjacencia[u].append((v, peso_final))
        self._adjacencia[v].append((u, peso_final))
        self._num_arestas += 1
        return True

    def remover_aresta(self, u: int, v: int) -> bool:
        """Remove a aresta nao direcionada entre u e v dos dois lados da lista.

        Returns:
            True se a aresta existia e foi removida; False caso contrario.
        """
        if not self.possui_aresta(u, v):
            return False

        self._adjacencia[u] = [
            (viz, w) for viz, w in self._adjacencia[u] if viz != v
        ]
        self._adjacencia[v] = [
            (viz, w) for viz, w in self._adjacencia[v] if viz != u
        ]
        self._num_arestas -= 1
        return True

    def vizinhos(self, u: int) -> list[Vizinho]:
        """Retorna a lista de vizinhos diretos de u no formato [(vizinho, peso), ...]."""
        if u not in self._adjacencia:
            raise KeyError(f"Vertice {u} nao encontrado no grafo.")
        return list(self._adjacencia[u])

    def arestas(self) -> list[tuple[int, int, float]]:
        """Retorna cada aresta nao direcionada uma unica vez como (u, v, peso) com u < v.

        Segue a convencao de enumeracao unica de grafos nao direcionados
        (Szwarcfiter, 2018, Secao 2.10).
        """
        lista_arestas: list[tuple[int, int, float]] = []
        for u, adj_u in self._adjacencia.items():
            for v, peso in adj_u:
                if u < v:
                    lista_arestas.append((u, v, peso))
        return lista_arestas

    def grau(self, u: int) -> int:
        """Retorna o grau d(u), isto e, a quantidade de arestas incidentes em u."""
        if u not in self._adjacencia:
            raise KeyError(f"Vertice {u} nao encontrado no grafo.")
        return len(self._adjacencia[u])

    def grau_medio(self) -> float:
        """Retorna o grau medio dos vertices: (2 * |E|) / |V|."""
        if self.num_vertices == 0:
            return 0.0
        return (2.0 * self.num_arestas) / self.num_vertices

    def densidade(self) -> float:
        """Retorna a densidade do grafo simples nao direcionado: 2|E| / (|V|(|V|-1))."""
        n = self.num_vertices
        if n <= 1:
            return 0.0
        return (2.0 * self.num_arestas) / (n * (n - 1))

    def custo_caminho(self, caminho: list[int]) -> float:
        """Calcula a distancia geometrica total somando os pesos das arestas de um caminho.

        Args:
            caminho: Sequencia ordenada de vertices [v0, v1, ..., vk].

        Returns:
            Soma dos pesos das arestas consecutivas (0.0 se caminho tiver 0 ou 1 vertice).

        Raises:
            ValueError: Se algum par consecutivo (vi, vi+1) nao possuir aresta no grafo.
        """
        if len(caminho) <= 1:
            return 0.0

        custo_total = 0.0
        for i in range(len(caminho) - 1):
            origem = caminho[i]
            destino = caminho[i + 1]
            peso = self.peso_aresta(origem, destino)
            if peso is None:
                raise ValueError(
                    f"Caminho invalido: nao existe aresta direta entre {origem} e {destino}."
                )
            custo_total += peso

        return custo_total

    def lista_adjacencia_dict(self) -> dict[int, list[Vizinho]]:
        """Retorna uma copia do dicionario da Lista de Adjacencia."""
        return {u: list(adj) for u, adj in self._adjacencia.items()}

    def formatar_lista_adjacencia(self, limite_vertices: int | None = None) -> str:
        """Formata a Lista de Adjacencia no padrao textual da especificacao (Secao 11).

        Exemplo:
            0 -> (3, 10.50), (7, 14.20)
        """
        ids = sorted(self._adjacencia.keys())
        if limite_vertices is not None:
            ids = ids[:limite_vertices]

        linhas: list[str] = []
        for u in ids:
            pares = ", ".join(f"({v}, {peso:.2f})" for v, peso in self._adjacencia[u])
            linhas.append(f"{u} -> {pares}" if pares else f"{u} -> (sem vizinhos)")
        return "\n".join(linhas)

    def resumo(self) -> dict[str, float | int]:
        """Retorna um dicionario com as metricas estruturais principais do grafo."""
        return {
            "num_vertices": self.num_vertices,
            "num_arestas": self.num_arestas,
            "grau_medio": round(self.grau_medio(), 4),
            "densidade": round(self.densidade(), 6),
        }
