# API de resultados do MercadoFacil

API HTTP **somente de leitura** sobre os resultados do pipeline. Ela lê quatro arquivos uma única vez, na inicialização, e responde sempre em JSON (`application/json; charset=utf-8`) com chaves ordenadas.

Implementação: `src/api.py` (biblioteca padrão do Python, sem framework).

## Como iniciar

A API precisa dos resultados do pipeline em uma pasta (aqui, `saida/`):

| Arquivo | Estágio que gera |
|---|---|
| `revenue_by_category.csv` | `sql` |
| `top_categories.csv` | `dw` |
| `dashboard_dataset.csv` | `viz` |
| `pipeline_summary.json` | `pipeline` |

Local ou dentro do contêiner:

~~~bash
./run.sh api --input saida --port 8000
~~~

Via Docker (a porta precisa ser publicada, então esta execução não usa `--network none`):

~~~powershell
docker run --rm -p 8000:8000 -v "${PWD}:/app" -w /app mercadofacil ./run.sh api --input saida --port 8000
~~~

- `--input` (obrigatório): pasta com os quatro arquivos.
- `--port` (opcional, padrão `8000`): inteiro de 1 a 65535.
- Se algum arquivo estiver ausente ou malformado, a API **não sobe** e termina com `ERRO ao iniciar a API: ...` e código de saída diferente de 0.
- Encerrar: `Ctrl+C`.

## Endpoints

Todos usam o método **GET**. A query string é ignorada.

| Método | Caminho | Descrição |
|---|---|---|
| GET | `/health` | Verifica se o serviço está no ar |
| GET | `/receita-por-categoria` | Receita de todas as categorias |
| GET | `/receita-por-categoria/<categoria>` | Receita de uma categoria |
| GET | `/top-categorias` | Ranking com participação percentual, ordenado por `rank` |
| GET | `/resumo` | Conteúdo de `pipeline_summary.json` |

### Formato dos valores

- `revenue` e `pct_share` são **strings** com exatamente duas casas decimais (`"885.52"`). `679.5` na origem sai como `"679.50"`.
- `rank` é inteiro.
- O nome da categoria na URL aceita percent-encoding (`%6Civros` equivale a `livros`).

## Exemplos

Valores da amostra em `data/amostra/`.

### GET /health

~~~powershell
curl.exe -i http://localhost:8000/health
~~~

~~~json
{"status": "ok"}
~~~

### GET /receita-por-categoria

~~~powershell
curl.exe http://localhost:8000/receita-por-categoria
~~~

~~~json
[{"category": "eletronicos", "revenue": "679.58"}, {"category": "livros", "revenue": "885.52"}, {"category": "moda", "revenue": "251.16"}]
~~~

### GET /receita-por-categoria/livros

~~~powershell
curl.exe http://localhost:8000/receita-por-categoria/livros
~~~

~~~json
{"category": "livros", "revenue": "885.52"}
~~~

### GET /top-categorias

~~~powershell
curl.exe http://localhost:8000/top-categorias
~~~

~~~json
[{"category": "livros", "pct_share": "48.76", "rank": 1, "revenue": "885.52"}, {"category": "eletronicos", "pct_share": "37.42", "rank": 2, "revenue": "679.58"}, {"category": "moda", "pct_share": "13.83", "rank": 3, "revenue": "251.16"}]
~~~

A soma de `pct_share` pode passar de 100 por centésimos (aqui, 100,01), porque cada linha é arredondada separadamente.

### GET /resumo

~~~powershell
curl.exe http://localhost:8000/resumo
~~~

~~~json
{"categorias_ranqueadas": ["livros", "eletronicos", "moda"], "event_counts": {"add_to_cart": 14, "purchase": 6, "view": 40}, "ml_accuracy": 0.9444, "products_por_categoria": {"eletronicos": 4, "livros": 3, "moda": 3}, "sentiment_counts": {"neg": 10, "neu": 3, "pos": 2}, "top_category": "livros", "usuarios_com_receita": 6}
~~~

## Erros

Todo erro também sai em JSON, no formato `{"erro": "<mensagem>"}`.

### 404 Not Found

Caminho inexistente, categoria inexistente ou caminho com segmentos a mais (por exemplo `/health/`).

~~~powershell
curl.exe -i http://localhost:8000/rota-que-nao-existe
~~~

~~~
HTTP/1.0 404 Not Found
Content-Type: application/json; charset=utf-8

{"erro": "caminho não encontrado"}
~~~

Categoria inexistente:

~~~json
{"erro": "categoria não encontrada"}
~~~

### 405 Method Not Allowed

Qualquer método diferente de GET (POST, PUT, DELETE, PATCH, HEAD), em qualquer caminho. A resposta inclui `Allow: GET`.

~~~powershell
curl.exe -i -X POST http://localhost:8000/
~~~

~~~
HTTP/1.0 405 Method Not Allowed
Content-Type: application/json; charset=utf-8
Allow: GET

{"erro": "método não permitido"}
~~~

## Testes

`tests/test_api.py` cobre todas as rotas, o 404, o 405 (incluindo `HEAD`), os erros de carregamento dos arquivos e a validação de porta:

~~~bash
python3 -m pytest tests/test_api.py -q
~~~

## Limitações

- Os dados são carregados uma vez; se o pipeline gerar novos arquivos, é preciso reiniciar a API.
- Sem autenticação nem HTTPS: serve resultados agregados e não deve ser exposta fora de um ambiente controlado.
- Sem paginação: as respostas têm poucas linhas (uma por categoria).