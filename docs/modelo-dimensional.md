# Modelo dimensional: MercadoFacil

Modelo em estrela proposto a partir de `events.jsonl` e `products.json`. O DDL está em `modelo-dimensional.sql`. É um desenho lógico: o estágio `dw.py` não carrega estas tabelas, apenas ranqueia as 5 categorias com maior receita a partir de um CSV agregado.

## Grão

Uma linha em `fato_evento` por evento (`event_id`), seja visualização, adição ao carrinho ou compra.

## Fato e dimensões

| Tabela | Chave | Conteúdo | Origem |
|---|---|---|---|
| `fato_evento` | `event_id` (dimensão degenerada) | chaves das dimensões, data e hora, preço do evento | `events.jsonl` |
| `dim_produto` | `sk_produto` | `product_id`, título, categoria, marca, preço de catálogo | `products.json` |
| `dim_usuario` | `sk_usuario` | `user_id` | `events.jsonl` |
| `dim_data` | `sk_data` (AAAAMMDD) | data, ano, mês, dia | `ts` |
| `dim_tipo_evento` | `sk_tipo_evento` | `event_type` | `events.jsonl` |

## Medidas

| Medida | Cálculo |
|---|---|
| Quantidade de eventos | `COUNT(*)` |
| Receita | `SUM(preco_evento)` somente onde `event_type = 'purchase'` |
| Compradores | `COUNT(DISTINCT sk_usuario)` nas compras (não é aditiva) |

`preco_evento` não deve ser somado sem filtrar o tipo, pois visualizações e carrinhos não são vendas.

## Geração das chaves

Regra proposta para a carga, ainda não implementada:

| Chave | Como é gerada |
|---|---|
| `sk_produto` | inteiro sequencial a partir de 1, em ordem de `product_id` |
| `sk_usuario` | inteiro sequencial a partir de 1, em ordem de `user_id` distinto |
| `sk_tipo_evento` | inteiro sequencial a partir de 1, em ordem alfabética de `event_type` distinto |
| `sk_data` | data UTC de `ts` no formato AAAAMMDD |

Em cargas seguintes, uma chave já atribuída é mantida e valores novos recebem o maior número existente mais 1. A fato é carregada depois das dimensões, buscando cada chave pelo identificador de origem.

## Consulta analítica

Receita por categoria:

```sql
SELECT p.categoria, SUM(f.preco_evento) AS receita
FROM fato_evento f
JOIN dim_produto p     ON p.sk_produto = f.sk_produto
JOIN dim_tipo_evento t ON t.sk_tipo_evento = f.sk_tipo_evento
WHERE t.event_type = 'purchase'
GROUP BY p.categoria
ORDER BY receita DESC, p.categoria;
```

## Decisões

- **Preço na fato:** o preço do evento é guardado separado do preço de catálogo, porque um mesmo produto pode aparecer com valores diferentes.
- **Chaves substitutas:** isolam o modelo de mudanças nos identificadores de origem.
- **Histórico do produto:** alterações de catálogo sobrescrevem o registro (SCD tipo 1). Para analisar mudanças de categoria ou marca no tempo, seria usado SCD tipo 2.
- **Fuso:** `ts` é um timestamp Unix, convertido em UTC.

## Limitações

- Não há campo de quantidade, então cada evento de compra é tratado como uma unidade.
- Não há identificador de pedido, o que impede calcular ticket médio por pedido.
- `dim_usuario` não tem atributos além do identificador, o que não permite análise por perfil.
