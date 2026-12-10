<div align="center">
  <img src="visualizador_web/static/assets/logo-grafo.png" alt="PRM Pathfinder 2D Logo" width="132" />
  <h1>PRM Pathfinder 2D</h1>
  <p><strong>Planejamento de Caminhos em Ambiente Contínuo 2D com Roadmap Probabilístico (PRM), Grafos Ponderados por Lista de Adjacência, BFS, DFS e Dijkstra</strong></p>
  <p>
    <img src="https://img.shields.io/badge/Python-3.11%2B-1e293b?style=flat-square&logo=python&logoColor=white" alt="Python 3.11+" />
    <img src="https://img.shields.io/badge/Core-100%25%20Python%20Puro-334155?style=flat-square" alt="100% Python Puro" />
    <img src="https://img.shields.io/badge/Visualizador-Web%20Interativo%20(Zero%20Framework)-0f766e?style=flat-square" alt="Visualizador Web" />
    <img src="https://img.shields.io/badge/Testes-57%20Passando%20(pytest)-15803d?style=flat-square" alt="Testes pytest" />
  </p>
</div>

---

## 1. Visão Geral

O **PRM Pathfinder 2D** é um sistema experimental reprodutível para planejamento de movimento de um robô móvel pontual em um espaço contínuo bidimensional $[0, 100] \times [0, 100]$ populado por obstáculos retangulares.

Para transformar o espaço livre contínuo em uma representação discreta tratável computacionalmente, o sistema constrói do zero um **Roadmap Probabilístico (PRM)** modelado como um **grafo não direcionado ponderado** $G = (V, E)$ em **Lista de Adjacência**, no qual cada vértice corresponde a uma configuração livre $(x, y) \in \mathcal{C}_{\text{free}}$ e cada aresta $(u, v)$ possui peso igual à distância euclidiana entre $u$ e $v$, existindo apenas quando o segmento retilíneo $\overline{uv}$ está completamente livre de colisão.

Sobre a mesma instância de grafo, o sistema executa e compara de forma controlada três algoritmos clássicos de busca:
- **BFS (Busca em Largura):** minimiza o número de arestas (saltos) no caminho;
- **DFS (Busca em Profundidade):** explora ramos em profundidade sem garantia de otimalidade em saltos ou distância;
- **Dijkstra:** encontra o caminho de menor distância euclidiana acumulada.

Além da interface de linha de comando (`main.py`) e do protocolo experimental automatizado (`experimentos.py`), o repositório inclui um **Visualizador Web Científico Interativo** (`visualizador_web/`) construído exclusivamente com a biblioteca padrão do Python (`http.server`) e HTML5 Canvas, conectado diretamente ao backend real do projeto.

---

## 2. Equipe

| # | Integrante |
| :-: | :--- |
| 1 | **Severino Alexandrino de Souza Neto** |
| 2 | **Fran Robson Martins de Souza** |
| 3 | **Raul Berger de Andrade Lima** |
| 4 | **Jenner Lucas Dos Santos Carneiro** |

---

## 3. Arquitetura e Organização do Projeto

### 3.1 Fluxo do Pipeline

```mermaid
flowchart LR
    A["1. Ambiente 2D<br/>mapa.py"] --> B["2. Validação por Grade<br/>Flood Fill 4-vizinhos"]
    B --> C["3. Amostragem & k-NN<br/>prm.py (sub-seed)"]
    C --> D["4. Detecção de Colisão<br/>P(α) + Liang-Barsky"]
    D --> E["5. Grafo Ponderado<br/>grafo.py (Lista de Adjacência)"]
    E --> F["6. Buscas em Grafo<br/>buscas.py (BFS / DFS / Dijkstra)"]
    F --> G["7. Experimentos & Métricas<br/>experimentos.py (CSV/JSON/MD/TeX)"]
    F --> H["8. Visualização<br/>visualizacao.py (300 DPI) + visualizador_web"]
```

### 3.2 Estrutura de Diretórios

```text
prm-pathfinder-2d/
├── mapa.py                          # Ambiente 2D, obstáculos AABB, colisão híbrida e validação por grade
├── grafo.py                         # Grafo não direcionado ponderado em Lista de Adjacência (implementação autoral)
├── prm.py                           # Amostragem livre, derivação de sub-seed, busca k-NN e construção do PRM
├── buscas.py                        # BFS, DFS iterativa, Dijkstra (min-heap), reconstrução e componentes conexos
├── visualizacao.py                  # Geração de figuras científicas (300 DPI, paleta acessível, modo rastreável)
├── experimentos.py                  # Protocolo experimental completo (Exp. 1, 2 e 3) e exportação CSV/JSON/MD/LaTeX
├── main.py                          # Interface de linha de comando (execução customizada, experimentos e servidor web)
├── visualizador_web/                # Laboratório visual interativo (zero dependências externas)
│   ├── __init__.py
│   ├── servidor.py                  # Servidor HTTP multithread (Python stdlib) conectado ao backend real
│   └── static/
│       ├── index.html               # Interface em 3 abas (Simulador/Animação, Rastreabilidade, Experimentos)
│       ├── styles.css               # Tema minimalista claro de alto contraste
│       ├── canvas_prm.js            # Renderizador HTML5 Canvas HiDPI (1:1 com Matplotlib) e animações
│       ├── app.js                   # Controlador de parâmetros, animações, inspetor de vértices e tabelas
│       └── assets/
│           └── logo-grafo.png       # Logotipo do projeto
├── tests/                           # Suíte automatizada de testes unitários, invariantes e integração HTTP (pytest)
│   ├── test_mapa.py
│   ├── test_grafo.py
│   ├── test_prm.py
│   ├── test_buscas.py
│   ├── test_visualizacao.py
│   ├── test_experimentos.py
│   └── test_visualizador_web.py
├── resultados/                      # Artefatos gerados de forma reprodutível pelo protocolo experimental
│   ├── dados/                       # Métricas brutas e agregadas (.csv e resumo_experimentos.json)
│   ├── tabelas/                     # Tabelas comparativas formatadas (.md e .tex com booktabs)
│   └── figuras/
│       ├── cenario_base/            # Mapa, PRM, BFS, DFS, Dijkstra e comparativo da seed base (102)
│       ├── rastreabilidade/         # Mapas de busca com rótulos de vértices (v0..v1) e pesos das arestas
│       └── experimentos/            # Mosaico 5 mapas, painéis 2×4 por seed e curvas de escalabilidade/sensibilidade
├── requirements.txt                 # Dependências mínimas (matplotlib e pytest)
├── pyproject.toml                   # Metadados do projeto e configuração do pytest
└── README.md
```

### 3.3 Responsabilidade de Cada Módulo

| Módulo | Papel Arquitetural | Principais Componentes |
| :--- | :--- | :--- |
| [`mapa.py`](mapa.py) | Modelagem geométrica do espaço contínuo | `Obstaculo` (AABB + Liang-Barsky), `Mapa`, `ponto_livre`, `segmento_livre`, `validar_alcancabilidade`, `gerar_mapa` |
| [`grafo.py`](grafo.py) | Estrutura de dados de grafo do zero | `distancia_euclidiana`, `Grafo` (Lista de Adjacência não direcionada ponderada), `custo_caminho`, `formatar_lista_adjacencia` |
| [`prm.py`](prm.py) | Discretização probabilística do espaço livre | `derivar_seed_prm`, `amostrar_pontos_livres`, `encontrar_k_vizinhos_mais_proximos`, `construir_prm`, `ResultadoPRM` |
| [`buscas.py`](buscas.py) | Algoritmos de busca e análise estrutural | `busca_largura`, `busca_profundidade`, `busca_dijkstra`, `reconstruir_caminho`, `contar_componentes_conexos`, `ResultadoBusca` |
| [`visualizacao.py`](visualizacao.py) | Plotagem científica estática (300 DPI) | `plotar_mapa`, `plotar_prm`, `plotar_busca`, `plotar_comparativo_buscas`, `plotar_mosaico_mapas`, painéis e curvas |
| [`experimentos.py`](experimentos.py) | Bateria experimental e exportação de dados | `executar_cenario`, `experimento_mapa_base_variando_n`, `experimento_multimapa_variando_n`, `experimento_sensibilidade_k` |
| [`main.py`](main.py) | Entrada unificada via terminal | CLI parametrizável (`--seed`, `-N`, `-k`, `--inicio`, `--objetivo`, `--mostrar-visitas`, `--experimentos`, `--web`) |
| [`visualizador_web/servidor.py`](visualizador_web/servidor.py) | API JSON e servidor local sem frameworks | `/api/executar`, `/api/experimentos`, `/figuras/*`, `/static/*` com proteção contra *path traversal* |

---

## 4. Metodologia, Algoritmos e Decisões Técnicas

Todo o núcleo algorítmico (modelagem de ambiente, detecção de colisão, grafo, PRM, busca de vizinhos, BFS, DFS, Dijkstra, reconstrução de caminhos e servidor web) foi implementado **100% do zero em Python puro**, sem uso de bibliotecas prontas de grafos ou planejamento de movimento.

### 4.1 Modelagem do Ambiente e Validação por Grade (`mapa.py`)
- **Domínio contínuo:** quadrado $[0, 100] \times [0, 100]$ com início padrão $S = (5.0, 5.0)$ e objetivo $G = (95.0, 95.0)$.
- **Obstáculos retangulares (AABB):** por padrão são gerados $10$ obstáculos com largura e altura sorteadas em $[8.0, 20.0]$, respeitando os limites do ambiente e garantindo que nem $S$ nem $G$ fiquem bloqueados.
- **Isolamento do gerador aleatório:** `gerar_mapa(seed=...)` instancia `random.Random(seed)` local, nunca contaminando o estado global de `random`.
- **Validação de alcançabilidade:** antes de aceitar um mapa, `validar_alcancabilidade()` discretiza o ambiente em uma grade regular de resolução `1.0 × 1.0` e executa uma BFS em 4 direções (cima, baixo, esquerda, direita) a partir de $S$ até $G$. Caso o mapa seja impossível, ele é descartado e uma nova tentativa é sorteada na mesma sequência determinística, registrando o contador `tentativas_geracao`.

### 4.2 Verificação Híbrida de Colisão de Segmentos (Melhoria de Rigor Geométrico)
A checagem básica de colisão de uma aresta $\overline{AB}$ discretiza o segmento pela equação paramétrica:

$$P(\alpha) = A + \alpha(B - A), \qquad \alpha \in [0, 1]$$

com passo adaptativo proporcional ao comprimento euclidiano do segmento. Durante a auditoria visual do roadmap, identificou-se que apenas a discretização por pontos pode permitir **cortes rasantes em quinas de obstáculos** cuja corda interna seja menor que o passo amostral.

Para eliminar esse defeito sem abrir mão da formulação paramétrica:
- Implementou-se o algoritmo analítico **Liang-Barsky** (`Obstaculo.intercepta_segmento`) em conjunto com a checagem paramétrica $P(\alpha)$ (`verificacao_exata=True` por padrão em `Mapa.segmento_livre`).
- **Resultado técnico:** garantia matemática de **0 penetrações em quinas**, preservando fidelidade física absoluta das arestas do grafo.

### 4.3 Representação de Grafo em Lista de Adjacência (`grafo.py`)
O grafo $G = (V, E)$ é representado por dicionários nativos (`_vertices` para coordenadas $(x, y)$ e `_adjacencia` para listas de pares `(vizinho, peso)`), mantendo invariantes estritas:
- **Não direcionado e simétrico:** inserir $(u, v, w)$ registra simultaneamente $(v, w)$ em `adj[u]` e $(u, w)$ em `adj[v]`;
- **Sem laços e sem duplicatas:** impede arestas $(u, u)$ e pesos negativos;
- **Peso euclidiano:** $w(u, v) = \sqrt{(x_u - x_v)^2 + (y_u - y_v)^2}$.

**Por que Lista de Adjacência e não Matriz de Adjacência?**
No PRM com $k$ pequeno (como $k = 5$), o número de arestas cresce linearmente com o número de vértices ($|E| = O(k \cdot |V|) \ll |V|^2$), caracterizando um **grafo esparso**. A Lista de Adjacência ocupa espaço linear $\Theta(|V| + |E|)$ e permite que BFS e DFS rodem em $O(|V| + |E|)$, enquanto uma Matriz de Adjacência desperdiçaria $\Theta(|V|^2)$ de memória armazenando majoritariamente zeros.

### 4.4 Construção do PRM e Derivação Determinística de Sub-seed (`prm.py`)
- **Convenção fixa de identificadores:** `v0` sempre representa o início $S$, `v1` representa o objetivo $G$, e `v2 .. v(N+1)` representam as $N$ amostras aleatórias válidas em espaço livre ($\mathcal{C}_{\text{free}}$), totalizando $|V| = N + 2$.
- **Derivação determinística de sub-seed (`seed_prm = seed_mapa + 1000`):** durante a validação inicial, observou-se que reutilizar literalmente a mesma `seed` no mapa e no PRM induzia correlação inicial no fluxo pseudoaleatório entre o primeiro obstáculo e as primeiras amostras. A derivação `derivar_seed_prm(mapa.seed)` (`OFFSET_SUBSEED_PRM = 1000`, ex.: `102 → 1102`) garante **independência estatística** entre a geometria do ambiente e a nuvem de amostras, preservando **reprodutibilidade total a partir de uma única seed**.
- **Busca de $k$-vizinhos mais próximos e deduplicação:** para cada vértice $u$, `encontrar_k_vizinhos_mais_proximos` ordena os demais vértices por distância euclidiana crescente (com desempate determinístico por ID) e seleciona os $k$ mais próximos. Os pares candidatos são deduplicados via conjunto canônico $(\min(u, v), \max(u, v))$ para evitar testes de colisão duplicados na mesma aresta.
- **Métricas instrumentadas:** o `ResultadoPRM` registra `amostras_rejeitadas`, `taxa_rejeicao_amostras`, `conexoes_testadas`, `conexoes_bloqueadas`, `taxa_colisao_arestas` e `tempo_construcao` via `time.perf_counter()`.

### 4.5 Algoritmos de Busca e Análise de Complexidade (`buscas.py`)

| Algoritmo | Estrutura Auxiliar | Critério de Otimização | Complexidade de Tempo | Complexidade de Espaço |
| :--- | :--- | :--- | :---: | :---: |
| **BFS** (`busca_largura`) | Fila FIFO (`collections.deque`) | Mínimo número de arestas (saltos) | $O(\|V\| + \|E\|)$ | $O(\|V\|)$ |
| **DFS** (`busca_profundidade`) | Pilha LIFO iterativa (`list`) | Primeiro caminho alcançável em profundidade | $O(\|V\| + \|E\|)$ | $O(\|V\|)$ |
| **Dijkstra** (`busca_dijkstra`) | Min-Heap binário (`heapq`) | Menor distância euclidiana total (ótimo) | $O((\|V\| + \|E\|)\log \|V\|)$ | $O(\|V\|)$ |
| **Construção PRM** (`construir_prm`) | Lista de Adjacência + ordenação $k$-NN | Conectividade probabilística local | $O(N^2 \log N + N k C_{\text{col}})$ | $O(N \cdot k)$ |

Detalhes de implementação relevantes:
- **DFS iterativa sem risco de *stack overflow*:** a pilha empilha vizinhos em ordem reversa (`reversed(grafo.vizinhos(u))`) para preservar exatamente a mesma ordem de exploração da DFS recursiva clássica, registrando o predecessor apenas no instante da visita efetiva (evitando sobrescrita incorreta de predecessores em ciclos).
- **Dijkstra com terminação ótima no *pop*:** o algoritmo só encerra ao extrair o vértice objetivo `v1` da fila de prioridade (`heapq`), garantindo a invariante de otimalidade mesmo quando um caminho provisório mais longo é descoberto antes do ótimo.
- **Observabilidade total:** todas as buscas retornam `ResultadoBusca` contendo `encontrou_caminho`, `caminho`, `ordem_visita`, `vertices_visitados`, `num_vertices_caminho`, `num_arestas_caminho`, `distancia_total` e `tempo_execucao`.

### 4.6 Política de Dependências e Autoria

| Categoria | Recursos Utilizados | Finalidade Exclusiva |
| :--- | :--- | :--- |
| **Núcleo do Projeto (Autoral)** | Python 3.11+ puro | Ambiente, obstáculos, colisão, grafo, PRM, $k$-NN, BFS, DFS, Dijkstra, reconstrução, experimentos |
| **Biblioteca Padrão Python** | `random`, `math`, `time`, `collections`, `heapq`, `argparse`, `csv`, `json`, `http.server` | RNG isolado, cálculos matemáticos, cronometragem, fila/heap, CLI, persistência e servidor web |
| **Visualização Estática** | `matplotlib >= 3.9` | Renderização de figuras científicas em 300 DPI |
| **Verificação Automatizada** | `pytest >= 8.0` | Suíte de 57 testes unitários, invariantes algorítmicas e integração HTTP |

---

## 5. Configuração de Seeds e Protocolo Experimental

### 5.1 Seeds Configuradas

| Papel | Seed do Mapa | Sub-seed do PRM (`seed + 1000`) | Característica Estrutural |
| :--- | :---: | :---: | :--- |
| **Cenário Base Oficial** | **`102`** | **`1102`** | Mapa conexo em 1 componente com $N=100, k=5$; evidencia contraste entre BFS (14 arestas) e Dijkstra (menor distância) |
| **Conjunto Multi-Mapa** | `101` | `1101` | Apresenta bolsão próximo ao objetivo (evidencia desconexão probabilística em $k=5$ e recuperação em $k=20$) |
| **Conjunto Multi-Mapa** | `102` | `1102` | Cenário base balanceado |
| **Conjunto Multi-Mapa** | `103` | `1103` | Navegação consistente em todos os níveis de $N$ |
| **Conjunto Multi-Mapa** | `104` | `1104` | Navegação consistente em todos os níveis de $N$ |
| **Conjunto Multi-Mapa** | `105` | `1105` | Passagem estreita (*narrow passage* de $1{,}97$ unidades), resolvida ao elevar densidade e conectividade ($N=500, k=20$) |

### 5.2 Os Três Experimentos Controlados (`experimentos.py`)

1. **Experimento 1 — Escalabilidade em $N$ no Mapa Base (`seed = 102`, $k = 5$):**
   Varia $N \in \{50, 100, 200, 500\}$, medindo crescimento de $|V|$, $|E|$, grau médio, densidade, componentes conexos, taxa de colisão, tempo de construção do PRM e métricas completas de BFS, DFS e Dijkstra.
2. **Experimento 2 — Avaliação Multi-Mapa em $N$ (`seeds = 101..105`, $k = 5$):**
   Executa a matriz $5\text{ mapas} \times 4\text{ níveis de }N$ ($20$ execuções), agregando **taxa de sucesso**, **média e desvio padrão** (com distâncias agregadas apenas sobre execuções válidas para evitar viés estatístico).
3. **Experimento 3 — Sensibilidade ao Número de Vizinhos $k$ (`seeds = 101..105`, $N = 100$):**
   Varia $k \in \{2, 3, 5, 10, 20\}$, analisando a transição de conectividade (redução de componentes conexos e aumento de taxa de sucesso) contra o crescimento da taxa de colisão e do tempo de construção.

Todos os dados brutos e agregados são salvos automaticamente em `resultados/dados/`, as tabelas formatadas em Markdown e LaTeX (`booktabs`) em `resultados/tabelas/`, e as 18 figuras em 300 DPI em `resultados/figuras/`.

---

## 6. Visualizador Web Científico Interativo

O projeto acompanha um painel web local (`visualizador_web/`) construído sem frameworks externos (`http.server` + HTML5 Canvas HiDPI), garantindo **paridade 100% bit-a-bit** com o backend Python puro:

- **Aba 1 — Simulador & Animação:** ajuste ao vivo de `seed`, `N`, `k`, número de obstáculos, $S(x, y)$ e $G(x, y)$; cenários rápidos (`101` a `105`); modos **Comparativo (3 buscas)**, **BFS**, **DFS**, **Dijkstra** e **Construção PRM** com animação passo a passo (`▶ Animar`, `◀ -1`, `+1 ▶`, barra de progresso e velocidade); **Inspetor de Vértice** interativo (hover/clique exibindo vizinhos e pesos exatos no Canvas); KPIs e tabela ao vivo.
- **Aba 2 — Lista de Adjacência & Rastreabilidade:** visualização filtrável da Lista de Adjacência completa (`u -> (v, peso), ...`), caminhos reconstruídos aresta a aresta com soma dos pesos e **ordem completa de visitação** (`ordem_visita`) dos três algoritmos.
- **Aba 3 — Experimentos & Figuras:** tabelas dos 3 experimentos (incluindo detalhamento das 20 execuções multi-mapa) e galeria filtrável das 18 figuras com visualização ampliada (*lightbox*).

---

## 7. Instalação e Execução Passo a Passo (Do Zero)

As instruções abaixo permitem reproduzir integralmente o ambiente — do clone até o visualizador web, experimentos e testes — em qualquer máquina com **Git** e **Python 3.11+**.

### Passo 1 — Clonar o Repositório

```bash
git clone https://github.com/SeverinoSouzaa/prm-pathfinder-2d.git
cd prm-pathfinder-2d
```

### Passo 2 — Criar e Ativar o Ambiente Virtual (`.venv`)

#### Linux / Ubuntu (WSL2) / macOS
```bash
python3 -m venv .venv
source .venv/bin/activate
```

> **Nota para Ubuntu/Debian:** caso o comando `python3 -m venv .venv` informe que o módulo `ensurepip` não está instalado, instale o pacote do sistema (`sudo apt update && sudo apt install -y python3-venv`) e repita o comando acima.

#### Windows (PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

> **Nota para Windows PowerShell:** se houver bloqueio de política de execução de scripts, rode uma única vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` ou invoque diretamente `.\.venv\Scripts\python.exe` nos comandos abaixo.

### Passo 3 — Instalar as Dependências

Com o ambiente virtual ativo (ou chamando o Python do `.venv` diretamente):

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

Dependências instaladas: apenas `matplotlib>=3.9` e `pytest>=8.0`.

### Passo 4 — Validar a Instalação com os Testes Automatizados

#### Linux / macOS / WSL2
```bash
.venv/bin/pytest
```

#### Windows (PowerShell)
```powershell
.\.venv\Scripts\pytest.exe
```

Saída esperada: **`57 passed`**, validando geometria, colisões exatas, grafo, PRM, buscas, visualizações, protocolo experimental e servidor web.

### Passo 5 — Iniciar o Visualizador Web Interativo

Você pode subir o servidor web de duas maneiras equivalentes:

#### Linux / macOS / WSL2
```bash
.venv/bin/python visualizador_web/servidor.py
# ou pelo ponto de entrada principal:
.venv/bin/python main.py --web --porta 8000
```

#### Windows (PowerShell)
```powershell
.\.venv\Scripts\python.exe visualizador_web\servidor.py
# ou:
.\.venv\Scripts\python.exe main.py --web --porta 8000
```

Em seguida, abra no navegador:

```text
http://127.0.0.1:8000
```

> Pressione `Ctrl + C` no terminal para encerrar o servidor. Caso a porta `8000` esteja ocupada, utilize `--porta 8080`.

### Passo 6 — Execução via Linha de Comando (`main.py`)

#### Rodar o cenário base oficial (`seed=102, N=100, k=5`)
```bash
.venv/bin/python main.py
```

#### Alterar parâmetros ao vivo (seed, $N$, $k$, $S$, $G$, obstáculos, ordem de visita e rótulos)
```bash
.venv/bin/python main.py \
  --seed 102 \
  --amostras 200 \
  --k 8 \
  --inicio 10 15 \
  --objetivo 90 85 \
  --obstaculos 10 \
  --mostrar-adj 10 \
  --mostrar-visitas \
  --rotulos
```

#### Regenerar todos os 3 experimentos, CSVs, JSON, tabelas (`.md`/`.tex`) e figuras oficiais
```bash
.venv/bin/python main.py --experimentos
```

#### Referência Completa de Argumentos da CLI

| Argumento | Padrão | Descrição |
| :--- | :---: | :--- |
| `--seed INT` | `102` | Seed do ambiente (sub-seed PRM derivada automaticamente como `seed + 1000`) |
| `-N`, `--amostras INT` | `100` | Quantidade $N$ de amostras aleatórias em espaço livre |
| `-k`, `--k INT` | `5` | Número $k$ de vizinhos mais próximos candidatos por vértice |
| `--inicio SX SY` | `5 5` | Coordenadas $(x, y)$ do ponto inicial $S$ (`v0`) |
| `--objetivo GX GY` | `95 95` | Coordenadas $(x, y)$ do ponto objetivo $G$ (`v1`) |
| `--obstaculos INT` | `10` | Quantidade de obstáculos retangulares gerados no mapa |
| `--mostrar-adj INT` | `6` | Quantidade de vértices exibidos da Lista de Adjacência (`0` oculta) |
| `--mostrar-visitas` | `False` | Imprime a ordem completa de visitação (`ordem_visita`) das três buscas |
| `--rotulos` | `False` | Exibe IDs dos vértices e pesos das arestas nos mapas de busca salvos |
| `--sem-figuras` | `False` | Executa apenas no terminal, sem salvar arquivos PNG |
| `--mostrar` | `False` | Abre as figuras interativamente em janela Matplotlib |
| `--saida PATH` | automático | Diretório customizado para salvar as figuras da execução |
| `--experimentos` | `False` | Executa a bateria completa dos 3 experimentos e regenera `resultados/` |
| `--web` | `False` | Inicia o Visualizador Web Interativo |
| `--host STR` / `--porta INT` | `127.0.0.1` / `8000` | Endereço e porta HTTP quando utilizado com `--web` |

---

## 8. Referências Bibliográficas

- **CORMEN, T. H.; LEISERSON, C. E.; RIVEST, R. L.; STEIN, C.** *Introduction to Algorithms*. 3rd ed. MIT Press, 2009. (Cap. 22: Elementary Graph Algorithms; Cap. 24: Single-Source Shortest Paths).
- **ERICKSON, J.** *Algorithms*. University of Illinois at Urbana-Champaign, 2019. (Cap. 5: Basic Graph Algorithms; Cap. 8: Shortest Paths).
- **GERAERTS, R.; OVERMARS, M. H.** A Comparative Study of Probabilistic Roadmap Planners. In: *Algorithmic Foundations of Robotics V* (WAFR), Springer, 2004, pp. 43–57.
- **KARAMAN, S.; FRAZZOLI, E.** Sampling-based Algorithms for Optimal Motion Planning. *The International Journal of Robotics Research (IJRR)*, v. 30, n. 7, pp. 846–894, 2011.
- **KAVRAKI, L. E.; ŠVESTKA, P.; LATOMBE, J.-C.; OVERMARS, M. H.** Probabilistic Roadmaps for Path Planning in High-Dimensional Configuration Spaces. *IEEE Transactions on Robotics and Automation*, v. 12, n. 4, pp. 566–580, 1996.
- **LAVALLE, S. M.** *Planning Algorithms*. Cambridge University Press, 2006. (Cap. 2: Discrete Planning; Cap. 5: Sampling-Based Motion Planning).
- **SZWARCFITER, J. L.** *Teoria Computacional de Grafos: Os Algoritmos*. Elsevier / GEN, 2018.
