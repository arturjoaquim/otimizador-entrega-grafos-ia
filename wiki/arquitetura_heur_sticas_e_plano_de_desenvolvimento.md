# Arquitetura, Heurísticas e Plano de Desenvolvimento

O desafio **"Rota Inteligente"** exige resolver um problema clássico de roteamento de veículos com múltiplos pontos (variação do Problema do Caixeiro Viajante — TSP) combinado com agrupamento de pedidos em horários de pico.

A arquitetura recomendada divide o problema em duas camadas (**"Dividir para Conquistar"**): primeiro agrupar os pedidos geograficamente e, em seguida, otimizar a rota dentro de cada grupo.

---

## 1. Arquitetura e Heurísticas Recomendadas

### Camada 1: Agrupamento de Pedidos (*Clustering*)
Em horários de pico (almoço/jantar), enviar um entregador por pedido ou calcular uma rota única para dezenas de pontos gera explosão combinatória.

* **Algoritmo Principal:** **K-Means**
  * **Por que usar:** Agrupa rapidamente pedidos próximos geograficamente em $k$ zonas (onde $k$ representa o número de entregadores disponíveis no turno).
  * **Heurísticas e Boas Práticas:**
    * **Escolha de $k$:** Utilize o **Método do Cotovelo (*Elbow*)** ou o **Coeficiente de Silhueta** para validar se o número de entregadores corresponde a uma divisão espacial natural, ou fixe $k = \text{número de entregadores ativos}$.
    * **Inicialização e Estabilidade:** Como o K-Means é sensível aos centróides iniciais e a *outliers* (um pedido muito distante do centro), execute múltiplas inicializações (`n_init` alto) e considere tratar pedidos extremamente isolados como rotas dedicadas (ou avalie o **DBSCAN** caso existam áreas com densidades muito irregulares).
    * **Escala:** Padronize ou garanta que latitude e longitude estejam na mesma escala métrica antes de calcular distâncias.

### Camada 2: Roteamento e Busca de Caminhos (Grafos e Otimização)
Com os pedidos divididos por entregador, o problema passa a ser encontrar o menor caminho entre os pontos de cada *cluster*.

* **Algoritmo de Busca Ponto-a-Ponto:** **A* (A-Estrela)**
  * **Por que usar:** Diferente da Busca em Largura (BFS) ou Profundidade (DFS) — que exploram o grafo "às cegas" e servem apenas como *baseline* de comparação —, o A* utiliza a função de avaliação $f(n) = g(n) + h(n)$ para guiar a busca em direção ao destino, reduzindo drasticamente os nós explorados.
  * **Heurística Admissível ($h(n)$):** Utilize a **Distância Euclidiana** (linha reta entre coordenadas) ou **Distância de Manhattan** (ideal se o mapa da região central tiver malha viária em grade/quarteirões). Como ambas nunca superestimam o custo real pelas ruas, garantem que o A* encontre o caminho ótimo.
  * **Pesos das Arestas ($g(n)$):** Modele o grafo como **dirigido** (para respeitar ruas de mão única) e atribua pesos dinâmicos baseados no **tempo estimado** (ex.: distância dividida pela velocidade média da via, aplicando um fator de penalidade nas arestas centrais durante horários de pico).

* **Ordenação de Múltiplas Paradas (TSP dentro do *Cluster*):**
  * Quando um entregador leva múltiplos pedidos por viagem (ex.: 3 a 6 entregas), é necessário definir a *ordem* de visita.
  * **Heurística Construtiva + Busca Local:** Use a heurística do **Vizinho Mais Próximo (*Nearest Neighbor*)** para gerar uma sequência inicial rápida e aplique **Hill Climbing** (ex.: movimentos *2-opt*, trocando a ordem de duas entregas) ou **Simulated Annealing** para escapar de ótimos locais e encurtar o trajeto total.

---

## 2. Plano de Desenvolvimento Passo a Passo

### Etapa 1: Modelagem de Dados e Grafo (`/data` e `/src`)
1. **Criar a representação da cidade:** Construa um grafo dirigido (usando `NetworkX` em Python ou estrutura própria com listas de adjacência) representando cruzamentos/bairros como nós e ruas como arestas.
2. **Simular cenários:** Gere arquivos CSV contendo os nós (`ID`, `nome`, `coordenadas X/Y`), arestas (`origem`, `destino`, `distância`, `tempo_normal`, `tempo_pico`) e uma base de pedidos simulando um horário de pico (ex.: 20 a 30 pedidos simultâneos).

### Etapa 2: Implementação do Módulo de *Clustering*
1. Implementar o **K-Means** para dividir os pedidos entre os entregadores disponíveis.
2. Gerar gráficos 2D mostrando os pedidos agrupados por cor e os centróides de cada zona.
3. Validar a qualidade dos grupos calculando o **Índice de Silhueta**.

### Etapa 3: Implementação dos Algoritmos de Busca e Otimização
1. Implementar o **A*** com heurística Euclidiana/Manhattan para calcular o menor caminho real entre dois pontos quaisquer do grafo.
2. Implementar **BFS** e **DFS** no mesmo grafo apenas para extrair métricas comparativas (tempo de execução, nós visitados e custo do caminho encontrado).
3. Implementar o sequenciador de entregas por *cluster* (Vizinho Mais Próximo + refinamento com Hill Climbing / *2-opt*) utilizando os custos reais calculados pelo A*.

### Etapa 4: Avaliação, Métricas e Visualização (`/docs`)
Para comprovar o ganho da solução frente ao método manual atual da *Sabor Express*, gere comparativos quantitativos:
* **Métricas de Roteamento:** Distância total percorrida ($\text{km}$), tempo total estimado de entrega ($\text{min}$) e redução percentual em relação a uma rota aleatória/manual.
* **Métricas de Eficiência Algorítmica:** Número de nós expandidos e tempo de processamento ($\text{ms}$) comparando **A* vs. BFS vs. DFS**.
* **Visualizações:** Plote o grafo da cidade destacando os *clusters* e as rotas finais traçadas para cada entregador.

### Etapa 5: Documentação e Entregáveis Finais
1. **Repositório GitHub:** Estruture nas pastas `/src` (código modularizado), `/data` (CSVs do grafo e pedidos) e `/docs` (diagramas e gráficos gerados).
2. **`README.md`:** Documente a arquitetura, justifique a escolha das heurísticas (por que A* com distância Euclidiana e K-Means), insira o diagrama do grafo e apresente a tabela comparativa de resultados.
3. **Vídeo Pitch (até 4 min):** Roteirize em 3 blocos:
   * *Bloco 1 (45s):* O problema de atrasos e custos da *Sabor Express*.
   * *Bloco 2 (1m30s):* A lógica em duas etapas (*Clustering* + A*).
   * *Bloco 3 (1m45s):* Demonstração do código rodando, gráficos gerados e ganhos obtidos.