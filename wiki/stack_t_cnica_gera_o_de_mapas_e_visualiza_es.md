# Stack Técnica, Geração de Mapas e Visualizações

Para maximizar a clareza visual dos ganhos e facilitar o desenvolvimento dos entregáveis (gráficos no `README.md`, arquivos CSV organizados e demonstração no vídeo pitch), a recomendação ideal é utilizar **Python** combinado com um **mapa urbano real (`OSMnx`)** ou um **grafo sintético controlado**.

---

## 1. Linguagem e Bibliotecas Recomendadas

**Python** é a escolha mais indicada porque concentra todo o ecossistema de grafos, aprendizado não supervisionado e visualização científica:

* **Manipulação de Grafos e Busca (`networkx` + `heapq`):**
  * Use `networkx` para armazenar o grafo dirigido, gerenciar atributos de nós/arestas e plotar a topologia.
  * *Dica de implementação:* Implemente o núcleo do **A***, **BFS** e **DFS** manualmente usando dicionários e `heapq` (fila de prioridade) para demonstrar domínio dos fundamentos algorítmicos exigidos na disciplina.
* **Clustering (`scikit-learn`):**
  * `sklearn.cluster.KMeans` para agrupar os pedidos por zona.
  * `sklearn.metrics.silhouette_score` para validar a qualidade e coesão dos agrupamentos.
* **Dados e Exportação CSV (`pandas` e `numpy`):**
  * Leitura, manipulação e exportação das tabelas de nós, arestas e pedidos exigidas na pasta `/data`.
* **Visualização Estática para GitHub/README (`matplotlib` e `seaborn`):**
  * Geração de gráficos de dispersão dos *clusters*, gráficos de barras comparativos e diagramas do grafo em alta resolução (`.png`).
* **Visualização Interativa para o Vídeo Pitch (`folium`):**
  * Gera mapas HTML interativos onde é possível dar zoom nas ruas, clicar nos pinos dos pedidos e exibir o trajeto colorido de cada entregador.

---

## 2. Como Gerar o Mapa: Real vs. Sintético

Você pode escolher entre duas abordagens principais dependendo do equilíbrio desejado entre realismo visual e controle didático:

### Opção A: Mapa Real de um Bairro Central via `OSMnx` (Mais Visual e Realista)
Como o desafio menciona que a *Sabor Express* atua na **"região central da cidade"**, você pode baixar a malha viária real de um bairro (ex.: Centro de São Paulo, Curitiba ou qualquer cidade) usando a biblioteca `osmnx`:
* **Como funciona:** Em poucas linhas de código, o `OSMnx` baixa as ruas reais (já respeitando mãos únicas, comprimento das vias e coordenadas latitude/longitude) e converte diretamente em um grafo do `NetworkX`.
* **Vantagem visual:** Ao plotar com `folium` ou `osmnx.plot_graph_routes`, as rotas aparecem desenhadas exatamente sobre as ruas e avenidas reais no mapa, gerando alto impacto visual no vídeo pitch.
* **Exportação para `/data`:** Salve os nós e arestas desse recorte em `nos.csv` e `arestas.csv` para cumprir o requisito de dados do repositório.

### Opção B: Mapa Sintético Controlado em CSV (Mais Didático e Previsível)
Criar uma grade urbana fictícia (ex.: 30 a 50 nós representando cruzamentos/bairros em um plano cartesiano $X, Y$ de $10\text{ km} \times 10\text{ km}$):
* **Como funciona:** Um script gera cruzamentos, conecta vias principais (mais rápidas) e vias secundárias (mais lentas), e insere gargalos propositais de trânsito no horário de pico.
* **Vantagem visual:** Como o grafo é menor e mais limpo, fica muito mais fácil enxergar os conjuntos aberto e fechado do A*, os pesos das arestas escritos nas linhas e a divisão exata dos centróides do K-Means sem poluição visual.

---

## 3. Gráficos Essenciais para Evidenciar o Ganho (Outputs)

Para comprovar os resultados no `README.md` e no vídeo pitch, gere estes **4 visuais principais** na pasta `/docs`:

1. **Mapa de Setorização (K-Means):**
   * Gráfico de dispersão mostrando os 25–30 pedidos do horário de pico coloridos por zona (Entregador 1, Entregador 2, Entregador 3), destacando a localização da loja (*Sabor Express*) e os centróides de cada *cluster*.
2. **Comparativo Visual de Rotas (Manual vs. IA):**
   * Dois mapas lado a lado:
     * *Esquerda (Baseline Manual/Aleatório):* Trajetos cruzados, idas e vindas desnecessárias e sobreposição de entregadores na mesma rua.
     * *Direita (Solução K-Means + A* + 2-opt):* Rotas limpas, contínuas e isoladas por zona.
3. **Gráfico de Barras — Eficiência Operacional (Impacto no Negócio):**
   * Comparando **Rota Manual** vs. **Rota Otimizada** em:
     * Distância total percorrida ($\text{km}$) — evidenciando economia de combustível.
     * Tempo médio de entrega ($\text{min}$) — evidenciando redução de atrasos.
4. **Gráfico de Barras — Eficiência Algorítmica (Desempenho Técnico):**
   * Comparando **BFS** vs. **DFS** vs. **A*** para encontrar o caminho entre dois extremos do mapa, mostrando:
     * Quantidade de nós explorados (onde o A* visita uma fração dos nós que BFS e DFS expandem).
     * Tempo de execução ($\text{ms}$) e custo do caminho encontrado.