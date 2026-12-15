# Rota Inteligente: Otimização de Entregas com Algoritmos de IA

Solução desenvolvida para a empresa local de delivery **Sabor Express**, utilizando algoritmos clássicos de Inteligência Artificial (aprendizado não supervisionado e busca heurística em grafos) para otimizar entregas em horários de pico.

---

## 1. Contextualização, Problema e Objetivos

Durante os horários de pico (almoço e jantar), a **Sabor Express** enfrenta atrasos frequentes, aumento no custo de combustível e insatisfação dos clientes por definir os percursos de forma manual e empírica. Sem setorização geográfica nem ordenação de paradas, os entregadores cruzam regiões opostas da cidade e enfrentam vias congestionadas.

### Objetivos
* **Modelar a região central da cidade** como um grafo dirigido ponderado (respeitando ruas de mão única, velocidades distintas entre avenidas e ruas secundárias e penalidades de trânsito no horário de pico).
* **Agrupar pedidos próximos geograficamente** em zonas eficientes para cada entregador disponível usando **K-Means**.
* **Calcular os caminhos mais rápidos** ponto a ponto utilizando **A\* (A-Estrela)** com heurística admissível, comparando-o com **BFS** e **DFS**.
* **Ordenar múltiplas paradas** dentro de cada zona (variação do Problema do Caixeiro Viajante — TSP) combinando **Vizinho Mais Próximo** e busca local **2-opt (Hill Climbing)**.
* **Comprovar quantitativamente os ganhos** em distância percorrida (km) e tempo de entrega (min) frente ao método manual atual.

---

## 2. Arquitetura da Solução ("Dividir para Conquistar")

A arquitetura divide o problema em duas camadas complementares:

### Camada 1: Setorização de Pedidos (*Clustering* com K-Means)
* **Algoritmo:** `KMeans` (`scikit-learn`) com `n_init=20` para estabilidade dos centróides e `k = 3` entregadores ativos.
* **Validação:** Avaliação do **Método do Cotovelo (Inércia)** e do **Coeficiente de Silhueta** para verificar a coesão espacial das zonas.
* **Por que usar:** Reduz a explosão combinatória do roteamento ao particionar os 27 pedidos simultâneos em 3 zonas geograficamente coesas antes da otimização de trajeto.

### Camada 2: Busca em Grafos e Otimização de Rotas
* **Busca Ponto-a-Ponto (A\*):** Implementado manualmente com fila de prioridade (`heapq`), minimizando $f(n) = g(n) + h(n)$:
  * $g(n)$: custo real acumulado em minutos no horário de pico (`tempo_pico_min`), considerando vias de mão única e gargalos centrais.
  * $h(n)$: distância euclidiana em linha reta dividida pela maior velocidade possível da malha viária ($\text{km/min}$), garantindo **admissibilidade** (nunca superestima o custo real, assegurando caminho ótimo mesmo na presença de avenidas diagonais).
* **Baselines de Busca:** **BFS** (Busca em Largura) e **DFS** (Busca em Profundidade) implementadas manualmente para comparação de nós expandidos, tempo de execução e qualidade do caminho encontrado.
* **Sequenciamento de Paradas (TSP por Zona):**
  1. Pré-computação da matriz de menores tempos reais via **A\*** entre a loja (`N14`) e os pedidos do cluster.
  2. Construção da sequência inicial com a heurística do **Vizinho Mais Próximo**.
  3. Refinamento iterativo com **Hill Climbing (2-opt)** para eliminar cruzamentos e reduzir o trajeto total.

---

## 3. Mapa Sintético da Cidade

Optou-se por um **mapa urbano sintético controlado** ($10\text{ km} \times 10\text{ km}$) gerado em CSV (`/data`), composto por:
* **36 nós** (`data/nos.csv`): cruzamentos em grade $6 \times 6$ com variação orgânica de coordenadas e a matriz **Sabor Express** no nó central `N14`.
* **120 arestas dirigidas** (`data/arestas.csv`): avenidas principais, ruas secundárias (com trechos alternados de **mão única**), 4 avenidas radiais e gargalos centrais de trânsito no horário de pico.
* **27 pedidos simultâneos** (`data/pedidos.csv`): simulando a demanda do horário de almoço.

![Mapa Sintético da Cidade](docs/00_grafo_cidade.png)

---

## 4. Resultados e Análise Comparativa

### 4.1. Escolha de $k$ (Método do Cotovelo) e Setorização Espacial (K-Means)
Para justificar a escolha do número de entregadores ($k = 3$) diante dos **27 pedidos simultâneos**, utilizou-se exclusivamente a **inércia** (soma das distâncias quadráticas até os centróides, em $\text{km}^2$) no **Método do Cotovelo**, observando que a partir de $k = 3$ o ganho marginal de compactação espacial diminui sensivelmente:

![Método do Cotovelo K-Means](docs/05_metodo_cotovelo_kmeans.png)

Complementarmente, avaliou-se a variação do **Índice de Silhueta** para $k \in \{2..7\}$, confirmando boa coesão espacial em $k = 3$ (**0,382**):

![Índice de Silhueta por k](docs/06_silhueta_kmeans.png)

Com $k = 3$ entregadores, o K-Means atingiu **Inércia = 171,72 km²** e **Índice de Silhueta = 0,382**, dividindo os 27 pedidos em 3 zonas equilibradas (7, 10 e 10 pedidos).

![Setorização K-Means](docs/01_setorizacao_kmeans.png)

### 4.2. Eficiência Operacional: Manual vs. IA (Rotas Reais via A\*)
Para comprovar a **economia real da Sabor Express** em quilômetros lineares percorridos ($\text{km}$) e tempo ($\text{min}$), todas as métricas operacionais abaixo são calculadas a partir da **soma das rotas reais obtidas pelo algoritmo A\*** sobre as ruas dirigidas do grafo:
| Métrica | Método Manual (Atual) | Solução IA (K-Means + A\* + 2-opt) | Redução |
| :--- | :---: | :---: | :---: |
| **Distância Total Percorrida** | 246,81 km | **76,47 km** | **-69,02%** |
| **Tempo Total de Frota** | 580,34 min | **186,46 min** | **-67,87%** |
| **Tempo Médio por Entregador** | 193,45 min | **62,15 min** | **-67,87%** |

![Comparativo Visual de Rotas](docs/02_comparativo_rotas.png)

![Eficiência Operacional](docs/03_eficiencia_operacional.png)

### 4.3. Eficiência Algorítmica: BFS vs. DFS vs. A\* (`N00` → `N35`)
| Algoritmo | Nós Expandidos | Tempo de Execução (ms) | Custo do Caminho (min) | Distância (km) |
| :--- | :---: | :---: | :---: | :---: |
| **BFS** | 36 | 0,060 ms | 46,15 min | 17,25 km |
| **DFS** | 36 | 0,034 ms | 45,41 min | 18,31 km |
| **A\*** | **35** | 0,161 ms | **41,38 min** *(ótimo)* | 17,27 km |

* **Análise:** Embora BFS e DFS executem com menor sobrecarga por nó (sem fila de prioridade nem heurística), ambos ignoram os pesos das arestas e retornam caminhos subótimos (até **11,5% mais lentos** no horário de pico). O **A\*** garante o caminho de menor tempo desviando dos gargalos centrais.

![Eficiência Algorítmica](docs/04_eficiencia_algoritmica.png)

---

## 5. Limitações e Melhorias Futuras

* **Limitações atuais:**
  * O modelo assume capacidade ilimitada de pedidos por viagem do entregador (na prática, bolsas térmicas comportam de 4 a 6 pedidos por saída).
  * Os pesos de tráfego são estáticos para o bloco de pico, sem atualização em tempo real por eventos imprevistos.
* **Melhorias sugeridas:**
  * Adicionar restrição de capacidade por entregador (*Capacitated VRP*) e janelas de tempo (*Time Windows*) para pedidos de prioridade `alta`.
  * Avaliar **DBSCAN** ou **K-Means com balanceamento de carga** caso ocorra grande desbalanceamento no volume de pedidos entre regiões.
  * Integrar dados reais via `OSMnx` e gerar mapas interativos em HTML com `Folium` mantendo o mesmo núcleo algorítmico.

---

## 6. Estrutura do Repositório

```text
├── data/
│   ├── nos.csv                  # Nós do grafo urbano (coordenadas X/Y e tipo)
│   ├── arestas.csv              # Arestas dirigidas, velocidades e tempos normal/pico
│   └── pedidos.csv              # 27 pedidos simulados no horário de pico
├── docs/
│   ├── 00_grafo_cidade.png      # Topologia do grafo sintético e gargalos
│   ├── 01_setorizacao_kmeans.png# Clusters K-Means e centróides
│   ├── 02_comparativo_rotas.png # Rotas manuais vs. rotas otimizadas
│   ├── 03_eficiencia_operacional.png # Impacto em distância e tempo
│   ├── 04_eficiencia_algoritmica.png # Comparativo BFS vs. DFS vs. A*
│   ├── 05_metodo_cotovelo_kmeans.png # Método do Cotovelo (Inércia em km²)
│   ├── 06_silhueta_kmeans.png   # Índice de Silhueta variando conforme k
│   └── metricas_resultados.json # Métricas consolidadas da execução
├── src/
│   ├── gerador_grafo.py         # Geração e leitura do grafo e pedidos em CSV
│   ├── agrupamento.py           # K-Means, Método do Cotovelo e Silhueta
│   ├── busca.py                 # Implementação manual de A*, BFS e DFS
│   ├── roteamento.py            # Vizinho Mais Próximo, 2-opt e baseline manual
│   ├── visualizacao.py          # Geração dos gráficos em alta resolução
│   └── main.py                  # Orquestrador completo do pipeline
├── tests/
│   ├── test_gerador_grafo.py
│   ├── test_agrupamento.py
│   ├── test_busca.py
│   └── test_roteamento.py
├── requirements.txt
└── README.md
```

---

## 7. Como Executar o Projeto

### Pré-requisitos
* Python 3.10+

### Instalação das dependências
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Executar o pipeline completo
Gera os arquivos CSV em `/data`, executa clustering, buscas, roteamento e salva os gráficos em `/docs`:
```bash
python -m src.main
```

### Executar os testes unitários
```bash
pytest -v
```
