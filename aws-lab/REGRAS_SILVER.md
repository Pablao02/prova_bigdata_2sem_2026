# Regras da camada Silver

Implementadas em `job/job.py`. Cada registro rejeitado recebe um único motivo, o da primeira regra que falhar, na ordem abaixo.

| Ordem | Campo | Condição de rejeição | Motivo registrado |
|---|---|---|---|
| 1 | linha inteira | JSON que não pode ser lido | `json_invalido` |
| 2 | `event_id`, `user_id`, `product_id`, `event_type`, `price`, `ts` | nulo, ausente ou vazio | `campo_obrigatorio_nulo` |
| 3 | `user_id`, `product_id`, `ts` | não é inteiro sem sinal | `tipo_de_dado_invalido` |
| 4 | `event_type` | diferente de `view`, `add_to_cart` e `purchase` | `tipo_evento_invalido` |
| 5 | `price` | não numérico, zero ou negativo | `preco_invalido` |
| 6 | `event_id` | repetido entre os registros válidos | `event_id_duplicado` |

Nas duplicidades, fica a ocorrência de menor `ts` (empate pelos demais campos).

## Destino dos dados

- **Raw:** arquivos originais, sem alteração.
- **Quarentena:** `quarantine/events`, em Parquet, com os valores originais e a coluna `motivo`.
- **Silver:** `silver/events` (tipado, particionado por `dt` em UTC) e `silver/products`.
- **Gold:** `gold/receita_por_categoria` (somente `purchase`, como no estágio SQL) e `gold/funil_por_categoria` (visualizações, carrinhos, compras, receita e compras por visualização).

## Observação

Eventos de produtos ausentes no catálogo permanecem na Silver, mas não entram nas tabelas Gold, porque a junção é interna.
