# Decisões técnicas

## wordcount
- **Problema:** contar a frequência das palavras dos títulos, mostrando as fases do MapReduce.
- **Escolha:** Python com `multiprocessing`: 3 mappers, shuffle por `crc32` da palavra e 2 reducers, com saída ordenada por frequência e depois por palavra.
- **Alternativas consideradas:** `reduceByKey` no Spark, que faria a divisão e o shuffle automaticamente.
- **Por que a escolha:** as fases map, shuffle e reduce ficam explícitas no código e no log. O `crc32` envia a mesma palavra sempre ao mesmo reducer, o que o `hash()` do Python não garante entre execuções. No teste em Docker sem rede, gerou 14 palavras.
- **Limitações e riscos:** lê o arquivo inteiro em memória, o shuffle roda em um só processo e a separação por espaços não trata maiúsculas nem pontuação.
- **O que mudaria em outro cenário:** com títulos que não coubessem em uma máquina, usaria Spark.

## stream
- **Problema:** contar eventos por tipo, tratando a entrada como um fluxo.
- **Escolha:** Spark Structured Streaming sobre arquivos de até 1.000 linhas, um por micro-lote, modo `complete` e gatilho `availableNow`.
- **Alternativas consideradas:** leitura em lote com `groupBy`, ou um consumidor de Kafka.
- **Por que a escolha:** usa a API de streaming sem exigir um broker, o que permite rodar sem rede e terminar sozinho. Os 60 eventos da amostra formam um único micro-lote.
- **Limitações e riscos:** não consome eventos continuamente. O checkpoint é temporário, então não há retomada após falha. JSON inválido interrompe a execução.
- **O que mudaria em outro cenário:** com eventos chegando em tempo real, usaria Kafka ou Kinesis, checkpoint persistente e janelas com watermark.

## NoSQL
- **Problema:** tratar os produtos como documentos e contar quantos há em cada categoria.
- **Escolha:** documentos JSON validados e normalizados em Python, com agregação por `Counter`, equivalente a `$group` seguido de `$sort`. Não há servidor de banco.
- **Alternativas consideradas:** MongoDB com pipeline de agregação.
- **Por que a escolha:** a entrada já é um array JSON pequeno, e a solução roda offline sem outro serviço. A validação rejeita chave repetida, preço não finito e categoria ausente.
- **Limitações e riscos:** não há índices, persistência nem consultas concorrentes. Um produto inválido interrompe todo o processamento.
- **O que mudaria em outro cenário:** com catálogo grande, atualizado por várias aplicações, usaria um banco de documentos.

## RDD
- **Problema:** somar a receita de cada usuário considerando só as compras.
- **Escolha:** API RDD do Spark: `filter` de `purchase`, `map` para (usuário, preço), `reduceByKey` e `sortByKey`, usando `Decimal`.
- **Alternativas consideradas:** DataFrame ou Spark SQL, que passam pelo otimizador Catalyst.
- **Por que a escolha:** `reduceByKey` combina os valores em cada partição antes do shuffle, reduzindo o tráfego em relação a `groupByKey`. `Decimal` evita erro de arredondamento em dinheiro.
- **Limitações e riscos:** funções Python em RDD têm custo de serialização. `collect` traz todos os usuários para o driver.
- **O que mudaria em outro cenário:** com muitos usuários, usaria DataFrame e gravaria direto em Parquet, sem `collect`.

## SQL
- **Problema:** calcular a receita por categoria cruzando eventos e produtos.
- **Escolha:** Spark SQL sobre Parquet, com `JOIN` por `product_id`, filtro de `purchase` e soma em `DECIMAL`.
- **Alternativas consideradas:** API DataFrame ou pandas.
- **Por que a escolha:** a regra fica legível em uma única consulta, o Parquet permite ler só as colunas usadas e `DECIMAL` evita erro de arredondamento.
- **Limitações e riscos:** o `JOIN` interno descarta compras de produtos ausentes no catálogo, sem avisar. Para 60 eventos, o custo de iniciar o Spark é maior que o necessário.
- **O que mudaria em outro cenário:** com muitos dados, particionaria os eventos por data. Só com dados pequenos, usaria pandas.

## ML
- **Problema:** prever conversão a partir de preço, razão de preço e grupo do usuário.
- **Escolha:** árvore de decisão do scikit-learn, 70% para treino e 30% para teste, `random_state=42`.
- **Alternativas consideradas:** regressão logística.
- **Por que a escolha:** a árvore capta relações não lineares sem padronizar as variáveis, e a semente fixa torna o resultado reproduzível. `event_type_idx` fica de fora, como exige o enunciado. Accuracy medida: 0.9444.
- **Limitações e riscos:** a árvore sem limite de profundidade tende a sobreajustar. A accuracy não foi comparada com a de prever sempre a classe majoritária.
- **O que mudaria em outro cenário:** com mais dados e classes desbalanceadas, usaria validação cruzada, precision, recall e limite de profundidade.

## NLP
- **Problema:** classificar o sentimento das 15 avaliações e contar seus tokens.
- **Escolha:** léxico de palavras positivas e negativas, comparando as ocorrências.
- **Alternativas consideradas:** classificador treinado ou modelo de linguagem pré-treinado.
- **Por que a escolha:** roda offline, sem dados rotulados para treino, e cada resultado pode ser explicado pelas palavras encontradas.
- **Limitações e riscos:** não trata negação: "nao gostei" soma um ponto de cada lado e vira neutro. Não normaliza maiúsculas, acentos nem pontuação.
- **O que mudaria em outro cenário:** com avaliações reais e rotuladas, treinaria um classificador e mediria o acerto.

## DW
- **Problema:** ranquear as 5 categorias com maior receita.
- **Escolha:** Python puro sobre o CSV agregado, ordenando por receita e, no empate, por categoria.
- **Alternativas consideradas:** função de janela `row_number` no Spark SQL.
- **Por que a escolha:** a entrada já está agregada, com uma linha por categoria, e não justifica outra sessão Spark.
- **Limitações e riscos:** não carrega o modelo dimensional descrito em `modelo-dimensional.md`.
- **O que mudaria em outro cenário:** com um warehouse carregado, o ranking seria uma consulta sobre a fato e as dimensões.

## visualização
- **Problema:** mostrar a receita por categoria e a participação de cada uma.
- **Escolha:** `viz.py` calcula o percentual e `charts.py` desenha barras e pizza com matplotlib.
- **Alternativas consideradas:** ferramenta de dashboard como Power BI.
- **Por que a escolha:** as imagens são geradas por código e versionadas. Barras comparam valores, e a pizza mostra proporção com no máximo 5 fatias.
- **Limitações e riscos:** gráficos estáticos. O matplotlib não está em `wheels/`, então `charts.py` não roda na imagem Docker.
- **O que mudaria em outro cenário:** para uso diário e com filtros, usaria um dashboard.

## pipeline integrado
- **Problema:** executar os estágios na ordem correta e consolidar os indicadores.
- **Escolha:** `pipeline.py` chama stream, nosql, rdd, sql, ml, nlp e dw como processos separados, usando `spark-submit` nos estágios Spark. PySpark 3.5.1 vem da imagem-base, e `SPARK_LOCAL_IP` e `SPARK_LOCAL_HOSTNAME` permitem rodar com `--network=none`.
- **Alternativas consideradas:** orquestrador como Airflow, ou uma única sessão Spark.
- **Por que a escolha:** não exige serviço extra, e a falha de um estágio interrompe o fluxo. Resultados antigos são apagados antes de cada execução.
- **Limitações e riscos:** execução sequencial, sem repetição automática, e o Spark é iniciado três vezes. `wordcount` e `viz` não fazem parte do fluxo.
- **O que mudaria em outro cenário:** com agendamento e dependências paralelas, usaria Airflow ou Step Functions.

## api
- **Problema:** disponibilizar os resultados do pipeline para consulta.
- **Escolha:** API HTTP somente de leitura, em JSON, que carrega os arquivos na inicialização.
- **Alternativas consideradas:** Flask ou FastAPI.
- **Por que a escolha:** não acrescenta dependência web à imagem offline. Nos testes, as cinco rotas GET responderam, além dos erros 404 e 405.
- **Limitações e riscos:** sem autenticação, escutando em `0.0.0.0`, e precisa reiniciar para ler dados novos.
- **O que mudaria em outro cenário:** em produção, usaria um framework com autenticação, HTTPS e banco de dados.


## Nuvem (AWS)

### Alternativa ao recurso bloqueado para criar o bucket
- **Problema:** uma service control policy nega `s3:GetBucketObjectLockConfiguration`, e o `aws_s3_bucket` do Terraform falha ao ler o bucket.
- **Escolha:** bucket gerenciado pela AWS CLI, com `create_bucket = false` no Terraform.
- **Alternativas consideradas:** repetir o `apply` ou criar tudo pelo console.
- **Por que a escolha:** a negação é explícita e repetir não a remove. O restante continua em código.
- **Limitações e riscos:** o bucket e o bloqueio público ficam fora do estado e precisam ser removidos à parte.
- **O que mudaria em outro cenário:** sem a restrição, o Terraform gerenciaria o bucket.

### Camadas raw, silver e gold
- **Problema:** separar o dado original do dado confiável e do dado de consumo.
- **Escolha:** raw sem alteração, silver validada em Parquet e gold agregada.
- **Alternativas consideradas:** transformar direto da raw para as agregações.
- **Por que a escolha:** permite reprocessar a partir da origem e auditar rejeitados. A soma de compras foi 1816,26 na raw e na silver.
- **Limitações e riscos:** armazena os dados mais de uma vez, e cada execução sobrescreve silver e gold.
- **O que mudaria em outro cenário:** com cargas diárias, processaria só as partições novas.

### Validação da silver e rejeitados
- **Problema:** impedir que registros inválidos ou repetidos alterem as métricas.
- **Escolha:** seis regras, com quarentena e um motivo por registro.
- **Alternativas consideradas:** descartar os inválidos ou interromper o job no primeiro erro.
- **Por que a escolha:** o job continua e o rejeitado pode ser investigado.
- **Limitações e riscos:** só o primeiro motivo é registrado, e a quarentena não gera alerta.
- **O que mudaria em outro cenário:** com contrato de qualidade, o job falharia acima de um limite de rejeição.

### Tabelas gold
- **Problema:** responder quanto cada categoria vende e onde os usuários desistem.
- **Escolha:** `receita_por_categoria` e `funil_por_categoria`.
- **Alternativas consideradas:** receita por usuário.
- **Por que a escolha:** a primeira permite conferir com o SQL local, e a segunda compara visualizações, carrinhos e compras sem expor usuários.
- **Limitações e riscos:** contagens agregadas não acompanham o percurso de cada usuário.
- **O que mudaria em outro cenário:** para recomendação, criaria uma tabela por usuário, com cuidados da LGPD.

### Tipo e número de workers
- **Problema:** executar o job com o menor custo razoável.
- **Escolha:** 2 workers G.1X, timeout de 30 minutos e sem repetição automática.
- **Alternativas consideradas:** mais workers ou G.2X.
- **Por que a escolha:** 2 é o mínimo para um job Spark, e a amostra tem 60 eventos.
- **Limitações e riscos:** não foi testado com volume grande.
- **O que mudaria em outro cenário:** aumentaria os workers conforme o tempo medido.

### Organização física comparada no Athena
- **Problema:** reduzir os bytes lidos por consulta.
- **Escolha:** Parquet particionado por `dt`.
- **Alternativas consideradas:** JSON sem partição.
- **Por que a escolha:** a mesma soma leu 540 bytes no Parquet e 7.790 no JSON.
- **Limitações e riscos:** o tempo foi de 694 ms contra 494 ms, e há só uma partição. Muitas partições pequenas pioram o desempenho.
- **O que mudaria em outro cenário:** com poucos dados por dia, particionaria por mês.
