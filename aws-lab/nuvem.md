# Nuvem: MercadoFacil na AWS

Executado no AWS Academy Learner Lab em 09/12/2026, região `us-east-1`, com a amostra `data/amostra` (60 eventos, 10 produtos). O job e o crawler usam a role `LabRole`.

## Reprodução

Com credenciais do Learner Lab em `~/.aws/credentials` (nunca no Git):

```powershell
$b = "SEU-BUCKET"
aws s3api create-bucket --bucket $b --region us-east-1
aws s3api put-public-access-block --bucket $b --public-access-block-configuration "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true"
```

Em `aws-lab/infra`, copie `terraform.tfvars.example` para `terraform.tfvars`, informe o bucket e use `create_bucket = false`:

```powershell
terraform fmt -check
terraform init
terraform validate
terraform plan "-out=lab.tfplan"
terraform apply lab.tfplan
```

Na raiz do projeto, envie os dados e execute:

```powershell
aws s3 cp data/amostra/events.jsonl s3://$b/raw/events/events.jsonl
aws s3 cp data/amostra/products.json s3://$b/raw/products/products.json
aws glue start-job-run --job-name mercadofacil-lakehouse
# aguarde SUCCEEDED
aws glue start-crawler --name mercadofacil-gold
```

Ao final: `terraform destroy` e `aws s3 rb s3://$b --force`.

## Bloqueio encontrado

O primeiro `terraform apply` criou o bucket, o banco e o crawler, mas falhou ao ler o bucket: `AccessDenied` em `s3:GetBucketObjectLockConfiguration`, por negação explícita em uma service control policy. A solução foi retirar o bucket do estado (`terraform state rm`), aplicar o bloqueio de acesso público pela AWS CLI e usar `create_bucket = false`. O `apply` seguinte criou o script e o job.

## Camadas

| Camada | Local no bucket | Conteúdo |
|---|---|---|
| Raw | `raw/events/`, `raw/products/` | arquivos originais |
| Silver | `silver/events/` (partição `dt`), `silver/products/` | dados tipados e sem duplicados, em Parquet |
| Quarentena | `quarantine/events/` | rejeitados com motivo |
| Gold | `gold/receita_por_categoria/`, `gold/funil_por_categoria/` | tabelas analíticas |

As regras estão em `REGRAS_SILVER.md`. Teste local das regras com `job/teste_sujo.jsonl`: RESUMO lidos=6 validos=1 rejeitados=5

## Athena

O crawler cataloga as duas tabelas Gold no banco `mercadofacil`. Em *Settings*, defina `s3://SEU-BUCKET/athena-results/` como local dos resultados.

```sql
SELECT category, revenue FROM receita_por_categoria ORDER BY revenue DESC;
```

| category | revenue |
|---|---|
| livros | 885.52 |
| eletronicos | 679.58 |
| moda | 251.16 |

## JSON sem partição e Parquet particionado

```sql
CREATE EXTERNAL TABLE raw_events (event_id string, user_id bigint, product_id bigint, event_type string, price double, ts bigint)
ROW FORMAT SERDE 'org.openx.data.jsonserde.JsonSerDe'
LOCATION 's3://SEU-BUCKET/raw/events/';

CREATE EXTERNAL TABLE silver_events (event_id string, user_id bigint, product_id bigint, event_type string, price decimal(18,4), event_time timestamp)
PARTITIONED BY (dt date) STORED AS PARQUET
LOCATION 's3://SEU-BUCKET/silver/events/';

MSCK REPAIR TABLE silver_events;

SELECT SUM(price) FROM raw_events WHERE event_type = 'purchase';
SELECT SUM(price) FROM silver_events WHERE event_type = 'purchase' AND dt = DATE '2024-01-01';
```

| Consulta | Bytes lidos | Tempo do motor | Resultado |
|---|---|---|---|
| JSON (raw) | 7.790 | 494 ms | 1816.26 |
| Parquet particionado (silver) | 540 | 694 ms | 1816.26 |

O Parquet leu cerca de 14 vezes menos bytes. Como todos os eventos são do mesmo dia, há uma só partição: o ganho vem do formato colunar, não da poda de partições. O tempo não melhorou nessa medição única, em um volume pequeno demais para comparar desempenho. As duas consultas seriam cobradas pelo mínimo de 10 MB.

## Armazenamento, processamento e custo

Preços consultados em 08 e 09/12/2026:

| Serviço | Preço | Fonte |
|---|---|---|
| Glue (Spark ETL) | US$ 0,44 por DPU-hora, mínimo de 1 minuto | https://aws.amazon.com/glue/pricing |
| Athena | US$ 5 por TB lido, mínimo de 10 MB | https://aws.amazon.com/athena/pricing/ |
| S3 Standard | US$ 0,023 por GB-mês (primeiros 50 TB) | https://upstash.com/blog/aws-s3-pricing-explained-2026 (fonte de terceiros) |

As páginas oficiais do Glue e do Athena não especificam que o valor é o de `us-east-1`; confirme na calculadora da AWS.

**Execução realizada:** 2 workers G.1X (2 DPU), 85 segundos. Custo estimado: US$ 0,0208.

**Estimativas para 1 TB (1.024 GB):**

| Item | Estimativa |
|---|---|
| Guardar 1 TB no S3 | US$ 23,55 por mês |
| Uma consulta Athena que leia 1 TB | US$ 5,00 |
| Job com 2 DPU, por hora de execução | US$ 0,88 |

Silver e Gold somam armazenamento ao da Raw. O tempo para processar 1 TB e a taxa de compressão não foram medidos. Esses valores são estimativas, não cobranças: o laboratório usa créditos, e a fatura não foi consultada.

## Permissões mínimas (proposta)

A `LabRole` é mais ampla que o necessário. Para o job e o crawler bastariam:

- `s3:ListBucket` no bucket, e `s3:GetObject`, `s3:PutObject`, `s3:DeleteObject` nos seus objetos;
- `glue:GetDatabase`, `GetTable`, `CreateTable`, `UpdateTable`, `GetPartition`, `BatchGetPartition`, `BatchCreatePartition`;
- `logs:CreateLogGroup`, `CreateLogStream`, `PutLogEvents`.

Quem implanta e consulta também precisa de `iam:PassRole` na role, das ações de criação e remoção dos recursos do Glue e do S3, e de `athena:StartQueryExecution`, `GetQueryExecution`, `GetQueryResults`. Essa lista não foi testada.
