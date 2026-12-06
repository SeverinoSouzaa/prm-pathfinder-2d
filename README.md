# PRM Pathfinder 2D — Planejamento de Caminhos com Grafos

Projeto desenvolvido para a disciplina **Algoritmos e Estruturas de Dados II (AED II)** — Engenharia de Software (UFAM / ICET).

O objetivo é modelar a navegação de um robô móvel em um ambiente bidimensional contínuo ($100 \times 100$) com obstáculos retangulares utilizando um **Probabilistic Roadmap (PRM) simplificado**, estrutura de **grafo não direcionado ponderado por Lista de Adjacência** construída do zero em Python puro, e análise comparativa dos algoritmos de busca **BFS**, **DFS** e **Dijkstra**.

> **Status:** Fase 1 concluída (estrutura do repositório e ambiente configurados). Os módulos do projeto serão implementados incrementalmente nas próximas etapas, e este `README.md` será expandido com instruções completas de execução e resultados ao final do desenvolvimento.

## Arquitetura Planejada

Estrutura fiel à especificação da disciplina, acrescida de diretórios dedicados a validação automatizada, reprodutibilidade experimental e relatório científico:

```text
prm-pathfinder-2d/
├── mapa.py              # Ambiente 2D, obstáculos, detecção de colisão e validação de alcançabilidade
├── grafo.py             # Grafo não direcionado ponderado com Lista de Adjacência (do zero)
├── prm.py               # Amostragem em espaço livre, k-vizinhos mais próximos e construção do roadmap
├── buscas.py            # BFS, DFS, Dijkstra (desafio opcional) e reconstrução de caminhos
├── visualizacao.py      # Geração de figuras científicas (mapa, PRM, caminhos e gráficos comparativos)
├── experimentos.py      # Execução controlada (variação de N e k), coleta de métricas e exportação
├── main.py              # Ponto de entrada via CLI (seed, S, G, N, k configuráveis)
├── tests/               # Testes unitários e de invariantes (pytest)
├── resultados/          # Saídas reprodutíveis dos experimentos
│   ├── dados/           # Métricas brutas e agregadas (.csv / .json)
│   ├── figuras/         # Imagens do mapa, PRM, buscas e curvas experimentais
│   └── tabelas/         # Tabelas formatadas (Markdown / LaTeX)
├── relatorio/           # Relatório científico em LaTeX
├── requirements.txt     # Dependências mínimas (matplotlib e pytest)
└── pyproject.toml       # Metadados do projeto e configuração do pytest
```
