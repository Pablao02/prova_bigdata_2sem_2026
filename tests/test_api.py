"""Testes da API de resultados (src/api.py).

Cada teste cria os arquivos de entrada numa pasta temporária e sobe o
servidor numa porta livre, então não depende de saida/ nem da rede.
"""
import argparse
import http.client
import json
import sys
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import api  # noqa: E402

# revenue de eletronicos tem 1 casa de propósito: a API deve devolver 679.50
RECEITA = "category,revenue\neletronicos,679.5\nlivros,885.52\nmoda,251.16\n"
TOP = "category,revenue,rank\nlivros,885.52,1\neletronicos,679.58,2\nmoda,251.16,3\n"
# fora de ordem de propósito: a API deve ordenar por rank
DASHBOARD = (
    "category,revenue,rank,pct_share\n"
    "moda,251.16,3,13.83\n"
    "livros,885.52,1,48.76\n"
    "eletronicos,679.58,2,37.42\n"
)
RESUMO = {"top_category": "livros", "ml_accuracy": 0.9444, "usuarios_com_receita": 6}


def escrever_dados(pasta, **substituicoes):
    arquivos = {
        "revenue_by_category.csv": RECEITA,
        "top_categories.csv": TOP,
        "dashboard_dataset.csv": DASHBOARD,
        "pipeline_summary.json": json.dumps(RESUMO),
    }
    arquivos.update(substituicoes)
    for nome, conteudo in arquivos.items():
        (Path(pasta) / nome).write_text(conteudo, encoding="utf-8")


@pytest.fixture
def porta(tmp_path):
    escrever_dados(tmp_path)
    servidor = api.criar_servidor(tmp_path, host="127.0.0.1", porta=0)
    thread = threading.Thread(target=servidor.serve_forever, daemon=True)
    thread.start()
    yield servidor.server_address[1]
    servidor.shutdown()
    servidor.server_close()


def requisitar(porta, metodo, caminho, corpo=None):
    conexao = http.client.HTTPConnection("127.0.0.1", porta, timeout=5)
    try:
        cabecalhos = {"Content-Type": "application/json"} if corpo else {}
        conexao.request(metodo, caminho, body=corpo, headers=cabecalhos)
        resposta = conexao.getresponse()
        bruto = resposta.read()
        return resposta, (json.loads(bruto) if bruto else None)
    finally:
        conexao.close()


# ---------- rotas que existem ----------

def test_health(porta):
    resposta, corpo = requisitar(porta, "GET", "/health")
    assert resposta.status == 200
    assert corpo == {"status": "ok"}
    assert resposta.getheader("Content-Type") == "application/json; charset=utf-8"


def test_query_string_e_ignorada(porta):
    resposta, corpo = requisitar(porta, "GET", "/health?x=1")
    assert resposta.status == 200
    assert corpo == {"status": "ok"}


def test_receita_por_categoria_lista_tudo_com_duas_casas(porta):
    resposta, corpo = requisitar(porta, "GET", "/receita-por-categoria")
    assert resposta.status == 200
    assert corpo == [
        {"category": "eletronicos", "revenue": "679.50"},
        {"category": "livros", "revenue": "885.52"},
        {"category": "moda", "revenue": "251.16"},
    ]


def test_receita_de_uma_categoria(porta):
    resposta, corpo = requisitar(porta, "GET", "/receita-por-categoria/livros")
    assert resposta.status == 200
    assert corpo == {"category": "livros", "revenue": "885.52"}


def test_categoria_com_percent_encoding(porta):
    resposta, corpo = requisitar(porta, "GET", "/receita-por-categoria/%6Civros")
    assert resposta.status == 200
    assert corpo["category"] == "livros"


def test_top_categorias_ordenado_por_rank(porta):
    resposta, corpo = requisitar(porta, "GET", "/top-categorias")
    assert resposta.status == 200
    assert [linha["rank"] for linha in corpo] == [1, 2, 3]
    assert [linha["category"] for linha in corpo] == ["livros", "eletronicos", "moda"]
    assert corpo[0] == {
        "category": "livros",
        "pct_share": "48.76",
        "rank": 1,
        "revenue": "885.52",
    }


def test_resumo(porta):
    resposta, corpo = requisitar(porta, "GET", "/resumo")
    assert resposta.status == 200
    assert corpo == RESUMO


# ---------- 404 ----------

@pytest.mark.parametrize(
    "caminho",
    [
        "/",
        "/nao-existe",
        "/health/",
        "/resumo/extra",
        "/receita-por-categoria/",
        "/receita-por-categoria/inexistente",
        "/receita-por-categoria/livros/extra",
        "/receita-por-categoria/a%2Fb",
    ],
)
def test_404_em_json(porta, caminho):
    resposta, corpo = requisitar(porta, "GET", caminho)
    assert resposta.status == 404
    assert resposta.getheader("Content-Type") == "application/json; charset=utf-8"
    assert "erro" in corpo


def test_404_categoria_tem_mensagem_propria(porta):
    _, corpo = requisitar(porta, "GET", "/receita-por-categoria/inexistente")
    assert corpo == {"erro": "categoria não encontrada"}


# ---------- 405 ----------

@pytest.mark.parametrize("metodo", ["POST", "PUT", "DELETE", "PATCH"])
def test_405_para_metodos_que_nao_sao_get(porta, metodo):
    resposta, corpo = requisitar(porta, metodo, "/health", corpo=b'{"a": 1}')
    assert resposta.status == 405
    assert resposta.getheader("Allow") == "GET"
    assert resposta.getheader("Content-Type") == "application/json; charset=utf-8"
    assert corpo == {"erro": "método não permitido"}


def test_405_na_raiz_e_em_rota_inexistente(porta):
    for caminho in ("/", "/nao-existe"):
        resposta, _ = requisitar(porta, "POST", caminho)
        assert resposta.status == 405


def test_405_para_head_sem_corpo(porta):
    resposta, corpo = requisitar(porta, "HEAD", "/health")
    assert resposta.status == 405
    assert resposta.getheader("Allow") == "GET"
    assert corpo is None


# ---------- carregamento dos arquivos ----------

def test_arquivo_ausente(tmp_path):
    escrever_dados(tmp_path)
    (tmp_path / "top_categories.csv").unlink()
    with pytest.raises(api.ErroDados, match="não encontrado"):
        api.carregar_dados(tmp_path)


def test_coluna_ausente(tmp_path):
    escrever_dados(tmp_path, **{"top_categories.csv": "category,revenue\nlivros,1.00\n"})
    with pytest.raises(api.ErroDados, match="colunas ausentes: rank"):
        api.carregar_dados(tmp_path)


@pytest.mark.parametrize("valor", ["abc", "nan", "inf", ""])
def test_receita_invalida(tmp_path, valor):
    escrever_dados(
        tmp_path, **{"revenue_by_category.csv": f"category,revenue\nlivros,{valor}\n"}
    )
    with pytest.raises(api.ErroDados, match="inválido"):
        api.carregar_dados(tmp_path)


def test_categoria_vazia(tmp_path):
    escrever_dados(tmp_path, **{"revenue_by_category.csv": "category,revenue\n,1.00\n"})
    with pytest.raises(api.ErroDados, match="inválido"):
        api.carregar_dados(tmp_path)


def test_linha_com_campos_a_mais(tmp_path):
    escrever_dados(
        tmp_path, **{"revenue_by_category.csv": "category,revenue\nlivros,1.00,extra\n"}
    )
    with pytest.raises(api.ErroDados, match="quantidade de campos"):
        api.carregar_dados(tmp_path)


def test_resumo_json_invalido(tmp_path):
    escrever_dados(tmp_path, **{"pipeline_summary.json": "{quebrado"})
    with pytest.raises(api.ErroDados, match="JSON inválido"):
        api.carregar_dados(tmp_path)


def test_resumo_com_nan_e_rejeitado(tmp_path):
    escrever_dados(tmp_path, **{"pipeline_summary.json": '{"x": NaN}'})
    with pytest.raises(api.ErroDados, match="JSON inválido"):
        api.carregar_dados(tmp_path)


def test_resumo_que_nao_e_objeto(tmp_path):
    escrever_dados(tmp_path, **{"pipeline_summary.json": "[1, 2]"})
    with pytest.raises(api.ErroDados, match="esperado um objeto"):
        api.carregar_dados(tmp_path)


# ---------- porta ----------

def test_porta_valida():
    assert api.porta_valida("8000") == 8000
    assert api.porta_valida("1") == 1
    assert api.porta_valida("65535") == 65535


@pytest.mark.parametrize("texto", ["0", "65536", "-1", "abc", ""])
def test_porta_invalida(texto):
    with pytest.raises(argparse.ArgumentTypeError):
        api.porta_valida(texto)