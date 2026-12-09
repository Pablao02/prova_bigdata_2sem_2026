# Fundamentos: MercadoFacil

## 1. Os 3 Vs

- **Volume:** a amostra do pipeline (`data/amostra`) contém 60 eventos, 10 produtos e 15 avaliações. Também foi gerado um conjunto de teste com 1.000 eventos (cerca de 0,12 MiB), em sete arquivos que somam cerca de 0,21 MiB. Nesse porte, uma única máquina é suficiente. O processamento distribuído passa a ser vantajoso quando o volume, o tempo de processamento ou os requisitos de disponibilidade ultrapassam o que ela atende.
- **Velocidade:** eventos de uma loja virtual são gerados continuamente, com picos em promoções. O estágio `stream` trata esse aspecto com Spark Structured Streaming: a entrada é dividida em partes de até 1.000 linhas, processadas uma por micro-lote (`maxFilesPerTrigger = 1`), com contagens acumuladas. Na amostra de 60 eventos, isso resulta em um único micro-lote. O modo `availableNow=True` processa os arquivos disponíveis e encerra, portanto não é um consumo permanente em tempo real.
- **Variedade:** há eventos e avaliações em JSONL (`events.jsonl`, `reviews.jsonl`), catálogo em JSON (`products.json`), Parquet para eventos, produtos e atributos do modelo, e CSV para resultados como receita por categoria e contagem de eventos. O texto das avaliações exige tratamento próprio no estágio de NLP.

## 2. Escalabilidade

A escalabilidade vertical aumenta CPU e memória de uma máquina. É simples, mas tem teto. A horizontal distribui o trabalho entre várias máquinas, o que o Spark faz ao dividir os dados em partições.

Para o crescimento dos eventos, o caminho é: armazenar em formato colunar (Parquet), particionar por uma coluna usada nos filtros (como a data) e aumentar o número de workers. Agregações e junções exigem troca de dados entre máquinas (shuffle), então dobrar os workers não garante metade do tempo.

## 3. HDFS: blocos e replicação

O HDFS divide cada arquivo em blocos (128 MB por padrão) e, com fator de replicação 3, guarda três cópias de cada bloco em nós diferentes.

Exemplo: um arquivo de 1 GB (1.024 MB) gera 8 blocos. Com replicação 3, são 24 cópias de blocos no total (já contando as 8 primeiras), ou 3.072 MB armazenados. A perda de um nó não elimina os dados, e o Spark pode processar cada bloco perto de onde ele está armazenado.

O custo é o triplo de armazenamento. Muitos arquivos pequenos também são um problema, porque cada arquivo e bloco consome memória do NameNode.

## 4. Ética e LGPD

Identificadores de usuário e históricos de compra ligados a uma pessoa são dados pessoais (Lei 13.709/2018). Cuidados para o MercadoFacil:

- **Finalidade e necessidade:** coletar e manter só o que a análise usa.
- **Pseudonimização:** substituir identificadores diretos. O dado pseudonimizado continua sendo pessoal se puder ser reassociado.
- **Segurança:** restringir o acesso, criptografar e não versionar credenciais.
- **Retenção:** definir prazo e forma de exclusão.
- **Uso responsável:** a receita por usuário permite criar perfis. Decisões automatizadas baseadas neles podem discriminar, e o titular pode pedir revisão (art. 20).

## 5. Limitações

- A solução foi testada localmente, em container, o que não demonstra desempenho em um cluster.
- A amostra tem 60 eventos e 15 avaliações, o que reduz a representatividade e limita a generalização do modelo de Machine Learning.
- No NLP, o vocabulário de sentimentos é limitado e pode falhar com ironia, contexto, negações e expressões ambíguas.
- A API carrega os dados na inicialização, então mudanças nos arquivos exigem reiniciá-la. Ela não tem autenticação e escuta em `0.0.0.0` (porta padrão 8000), então quem alcançar essa porta pode ler os dados.
- Na tentativa de geração em escala, o ambiente Docker/WSL consumiu muito disco e o processamento foi interrompido.

