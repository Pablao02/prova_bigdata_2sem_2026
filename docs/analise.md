# Análise dos resultados: MercadoFacil

Resultados de `saida/pipeline_summary.json`, obtidos com a amostra `data/amostra`.

## Resultados gerais

Foram 60 eventos: 40 visualizações, 14 adições ao carrinho e 6 compras. Há 15 compras para cada 100 visualizações, e a maior queda está entre ver o produto e colocá-lo no carrinho. São contagens agregadas, não o acompanhamento de cada usuário.

Livros lidera a receita, seguido de eletrônicos e moda, embora eletrônicos tenha mais produtos (4, contra 3 de livros). Ter mais itens no catálogo não significou vender mais. Seis usuários geraram receita com seis compras, ou seja, uma compra cada, sem recorrência observada.

## Machine Learning

Uma árvore de decisão prevê a conversão a partir de `price`, `price_ratio` e `user_bucket`, com 70% dos dados para treino e 30% para teste (`random_state=42`). `event_type_idx` fica fora das variáveis. A acurácia foi de 94,44%.

Esse valor não prova que o modelo é bom. Não foi implementada comparação com um baseline, como prever sempre a classe mais frequente. Se as conversões forem raras, esse classificador simples também teria acurácia alta. Além disso, o teste é pequeno e usa uma única divisão.

## NLP

Das 15 avaliações, 10 foram classificadas como negativas, 3 como neutras e 2 como positivas. Isso sugere insatisfação a investigar, mas a classificação por léxico não foi comparada com rótulos humanos. A palavra "nao" conta como negativa mesmo em frases elogiosas, o que pode inflar esse grupo.

## Limitações

- Amostra pequena, sem representatividade para decisões de negócio.
- Vocabulário de sentimentos limitado.
- Ausência de compreensão de contexto, ironia e negação.

## Melhorias futuras

- Coletar mais dados e períodos diferentes.
- Usar validação cruzada estratificada e comparar com um baseline.
- Medir precision, recall e F1.
- Ampliar o vocabulário, tratar negações e validar com avaliações rotuladas.
