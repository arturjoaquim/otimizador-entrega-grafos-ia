# Rota Inteligente: Otimização de Entregas com Algoritmos de IA

## 1. Contextualização e Desafio

Você foi contratado por uma pequena empresa local de delivery de alimentos, chamada **“Sabor Express”**, que atua na região central da cidade. Essa empresa tem enfrentado grandes desafios para gerenciar suas entregas durante horários de pico, especialmente em períodos de alta demanda, como hora do almoço e jantar. Frequentemente, os entregadores demoram mais que o previsto, percorrendo rotas ineficientes, o que gera atrasos, aumento no custo de combustível e, consequentemente, insatisfação dos clientes.

O proprietário da empresa percebe que, para se manter competitivo no mercado, é essencial tornar as entregas mais rápidas, eficientes e econômicas. Atualmente, os percursos são definidos de forma manual, baseados apenas na experiência dos entregadores, sem qualquer apoio tecnológico.

Diante desse cenário, sua missão é desenvolver uma solução inteligente, baseada em algoritmos de Inteligência Artificial, capaz de sugerir as melhores rotas para os entregadores. Para isso, você deverá considerar a cidade como um grafo, onde os pontos representam bairros ou locais de entrega e as arestas representam as ruas, com pesos baseados em distância ou tempo estimado.

O problema a ser resolvido consiste em implementar um algoritmo que encontre, de forma eficiente, o menor caminho entre múltiplos pontos de entrega, considerando as restrições urbanas. Além disso, em situações com muitos pedidos, você deverá pensar em uma estratégia de agrupamento de entregas próximas, utilizando algoritmos de *clustering*, otimizando o trabalho dos entregadores.

Esse desafio exige que você utilize conhecimentos de algoritmos de busca (como A* ou busca em largura/profundidade), representação de problemas com grafos, e aprendizado não supervisionado (como K-Means) para agrupar entregas em zonas eficientes. Além disso, será necessário avaliar e comparar as soluções propostas com métricas adequadas.

Sua solução deverá refletir raciocínio analítico, visão sistêmica e criatividade na aplicação dos conceitos de IA. O sucesso desse projeto pode impactar diretamente os resultados da empresa, proporcionando melhor qualidade no serviço, redução de custos operacionais e aumento da satisfação dos clientes.

---

## 2. Entregáveis e Distribuição da Pontuação

Sua entrega final da disciplina **Artificial Intelligence Fundamentals** será composta por **três entregáveis obrigatórios**, totalizando **8,0 pontos**. O objetivo é resolver um problema computacional utilizando algoritmos de inteligência artificial clássicos (como A*, BFS, DFS, K-Means), documentar todas as decisões de projeto e comunicar com clareza a solução implementada.

### 2.1. Parte Teórica – Documentação no README
O repositório deve conter um `README.md` completo e bem estruturado, incluindo:
* Descrição do problema, desafio proposto e objetivos;
* Explicação detalhada da abordagem adotada;
* Algoritmos utilizados (ex.: A*, BFS, DFS, K-Means etc.);
* Diagrama do grafo/modelo usado na solução (gerado por código ou imagem estática);
* Análise dos resultados, eficiência da solução, limitações encontradas e sugestões de melhoria.

### 2.2. Parte Prática – Projeto no GitHub
O projeto deve estar disponível em um **repositório público no GitHub**, contendo:
* Código-fonte completo, funcional e organizado (ex.: `/src`, `/data`, `/docs`);
* Arquivos de dados utilizados (ex.: CSVs com mapa, grafo, pontos de entrega);
* Outputs relevantes (imagens, prints, gráficos);
* Instruções claras para execução do projeto, com bibliotecas necessárias, comandos e passo a passo.

### 2.3. Vídeo Pitch de até 4 minutos
Grave um vídeo curto explicando de forma objetiva:
* O problema resolvido;
* A lógica da solução adotada;
* O funcionamento do código e os resultados obtidos.

> **Nota:** O vídeo deve ser postado no YouTube (pode ser configurado como *não listado*) e o link deve ser enviado para avaliação. Capriche na organização e na explicação da solução — este é o momento de demonstrar seu domínio dos fundamentos da inteligência artificial, da lógica algorítmica e da comunicação técnica aplicada a projetos computacionais.