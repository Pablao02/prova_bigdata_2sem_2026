# Planejamento: MercadoFacil

## Problema

A MercadoFacil gera eventos de navegação e compra, um catálogo de produtos e avaliações em formatos diferentes. Sem tratamento, não é possível responder quais categorias geram receita, como os usuários se comportam e o que as avaliações indicam.

## Objetivos

- Processar os dados em um pipeline reprodutível, que rode em container sem rede.
- Gerar métricas de eventos e de receita por categoria e por usuário.
- Analisar o sentimento das avaliações e treinar um modelo de Machine Learning.
- Disponibilizar os resultados por uma API de leitura e por gráficos.
- Levar o processamento para a AWS em camadas raw, silver e gold.

## Arquitetura

- **Local (implementada):** arquivos de entrada, estágios em `src/` executados pelo `run.sh` dentro do Docker, resultados em `saida/` e consulta pela API.
- **Nuvem (planejada):** dados brutos na camada raw, validação na silver, agregações na gold com job Glue, consultas no Athena e infraestrutura em Terraform.

## Ferramentas

| Ferramenta | Uso |
|---|---|
| Python 3.10 | estágios e API |
| Spark 3.5.1 | processamento e streaming |
| pandas e PyArrow | manipulação de dados e Parquet |
| scikit-learn | Machine Learning |
| pytest | testes |
| Docker | ambiente reprodutível e execução offline |
| Terraform, Glue e Athena | etapa de nuvem (planejada) |

## Riscos

| Risco | Resposta |
|---|---|
| Permissões do Learner Lab bloqueiam a criação de bucket | buscar alternativa permitida e documentar o bloqueio |
| Geração em escala consome muito disco no Docker/WSL | desenvolver com a amostra e registrar a limitação |
| Dependências indisponíveis sem rede | manter os pacotes em `wheels/` |
| Prazo insuficiente para a nuvem | priorizar a entrega local e declarar o que não foi executado |

## Cronograma

| Etapa | Período | Situação |
|---|---|---|
| Estágios locais, Docker e API | 06 a 08/12 | concluída |
| Documentação | 08 a 09/12 | em andamento |
| Nuvem (AWS) | 09/12 | pendente |
| Entrega e Pull Request | 09/12 | pendente |


## Diagrama de arquitetura

Fluxo dos dados da entrada até os resultados locais, e a arquitetura planejada para a AWS.

![Arquitetura do projeto](img/arquitetura.png)

Arquivo editável: `arquitetura.mmd`
