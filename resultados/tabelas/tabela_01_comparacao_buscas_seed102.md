# Tabela 1 — Comparação BFS × DFS × Dijkstra no Cenário Base (Seções 14 e 25)

> **Configuração:** Mapa oficial `seed = 102` (sub-seed PRM `1102`), `N = 100`, `k = 5`, `Vértices = 102`, `Arestas = 298`, `Grau médio = 5.84`.

| Algoritmo | Encontrou? | Vértices Visitados | Vértices no Caminho | Arestas no Caminho | Distância Total | Tempo (ms) |
| --------- | :--------: | -----------------: | ------------------: | -----------------: | --------------: | ---------: |
| BFS       |    Sim     |                100 |                  15 |                 14 |          215.28 |      0.077 |
| DFS       |    Sim     |                 39 |                  30 |                 29 |          273.90 |      0.050 |
| Dijkstra  |    Sim     |                102 |                  16 |                 15 |          180.75 |      0.213 |
