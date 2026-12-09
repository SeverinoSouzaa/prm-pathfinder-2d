# Tabela 2 — Experimento 1: Escalabilidade em N no Mapa Base Oficial (Seções 16 e 17)

> **Configuração:** `seed = 102`, `k = 5` fixo, variando `N = 50, 100, 200, 500`.

## Parte A — Estrutura do Grafo PRM e Tempo de Construção

|   N | Vértices | Arestas | Grau Médio | Componentes | Achou? | Tempo PRM (ms) |
| --: | -------: | ------: | ---------: | ----------: | :----: | -------------: |
|  50 |       52 |     147 |       5.65 |           1 |  Sim   |          11.18 |
| 100 |      102 |     298 |       5.84 |           1 |  Sim   |          19.65 |
| 200 |      202 |     604 |       5.98 |           1 |  Sim   |          43.98 |
| 500 |      502 |    1520 |       6.06 |           2 |  Sim   |         187.23 |

## Parte B — Desempenho das Buscas (BFS × DFS × Dijkstra)

|   N | Vis. BFS | Vis. DFS | Vis. Dijk. | Arestas BFS | Arestas DFS | Arestas Dijk. | Dist. BFS | Dist. DFS | Dist. Dijk. | Tempo BFS (ms) | Tempo DFS (ms) | Tempo Dijk. (ms) |
| --: | -------: | -------: | ---------: | ----------: | ----------: | ------------: | --------: | --------: | ----------: | -------------: | -------------: | ---------------: |
|  50 |       32 |       21 |         33 |           9 |          20 |             9 |    162.36 |    269.06 |      160.87 |          0.058 |          0.037 |            0.057 |
| 100 |      100 |       39 |        102 |          14 |          29 |            15 |    215.28 |    273.90 |      180.75 |          0.077 |          0.050 |            0.213 |
| 200 |      201 |      171 |        202 |          21 |          59 |            22 |    185.55 |    358.74 |      168.69 |          0.150 |          0.198 |            0.267 |
| 500 |      493 |      126 |        487 |          31 |         113 |            33 |    154.04 |    398.21 |      152.05 |          0.352 |          0.174 |            0.720 |
