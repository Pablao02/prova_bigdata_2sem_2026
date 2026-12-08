"""API somente de leitura sobre os resultados do pipeline.

Uso: python src/api.py --input saida --port 8000
"""
import argparse
import csv
import io
import json
import sys
from decimal import ROUND_HALF_UP, Decimal
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit


class ErroDados(Exception):
    """Arquivo de entrada ausente ou malformado."""


def _texto(valor):
    if not valor:
        raise ValueError("valor vazio")
    return valor


def _duas_casas(valor):
    numero = Decimal(valor)
    if not numero.is_finite():
        raise ValueError("número não finito")
    return str(numero.quantize(Decimal("0.01"), ROUND_HALF_UP))


COLUNAS = {"category": _texto, "revenue": _duas_casas, "rank": int, "pct_share": _duas_casas}


def _ler_texto(caminho):
    try:
        return caminho.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        raise ErroDados(f"{caminho.name}: arquivo não encontrado em {caminho.parent}") from None
    except (OSError, UnicodeDecodeError) as erro:
        raise ErroDados(f"{caminho.name}: não foi possível ler ({erro})") from None


def _ler_csv(caminho, colunas):
    leitor = csv.DictReader(io.StringIO(_ler_texto(caminho), newline=""), strict=True)
    linhas = []
    try:
        faltam = [c for c in colunas if c not in (leitor.fieldnames or [])]
        if faltam:
            raise ErroDados(f"{caminho.name}: colunas ausentes: {', '.join(faltam)}")
        for registro in leitor:
            local = f"{caminho.name}, linha {leitor.line_num}"
            if None in registro or None in registro.values():
                raise ErroDados(f"{local}: quantidade de campos incorreta")
            linha = {}
            for coluna in colunas:
                try:
                    linha[coluna] = COLUNAS[coluna](registro[coluna])
                except (ValueError, ArithmeticError):
                    raise ErroDados(
                        f"{local}: '{coluna}' inválido: {registro[coluna]!r}"
                    ) from None
            linhas.append(linha)
    except csv.Error as erro:
        raise ErroDados(f"{caminho.name}: CSV malformado ({erro})") from None
    return linhas


def _rejeitar_constante(valor):
    raise ValueError(f"valor não permitido: {valor}")


def _ler_resumo(caminho):
    texto = _ler_texto(caminho)
    try:
        resumo = json.loads(texto, parse_constant=_rejeitar_constante)
    except ValueError as erro:
        raise ErroDados(f"{caminho.name}: JSON inválido ({erro})") from None
    if not isinstance(resumo, dict):
        raise ErroDados(f"{caminho.name}: esperado um objeto JSON")
    return resumo


def carregar_dados(pasta):
    """Lê os quatro arquivos uma única vez, na inicialização."""
    receitas = _ler_csv(pasta / "revenue_by_category.csv", ["category", "revenue"])
    ranking = _ler_csv(pasta / "top_categories.csv", ["category", "revenue", "rank"])
    dashboard = _ler_csv(
        pasta / "dashboard_dataset.csv", ["category", "revenue", "rank", "pct_share"]
    )
    return {
        "receitas": receitas,
        "por_categoria": {r["category"]: r for r in receitas},
        "ranking": ranking,
        "dashboard": sorted(dashboard, key=lambda r: r["rank"]),
        "resumo": _ler_resumo(pasta / "pipeline_summary.json"),
    }


class Handler(BaseHTTPRequestHandler):
    timeout = 10  # libera a thread se o cliente parar de responder

    def do_GET(self):
        dados = self.server.dados
        caminho = urlsplit(self.path).path
        prefixo = "/receita-por-categoria/"

        if caminho == "/health":
            self._responder({"status": "ok"})
        elif caminho == "/receita-por-categoria":
            self._responder(dados["receitas"])
        elif caminho.startswith(prefixo):
            # só um segmento: barra faz parte do nome apenas se vier como %2F
            segmento = caminho[len(prefixo):]
            item = None if "/" in segmento else dados["por_categoria"].get(unquote(segmento))
            if item is None:
                self._responder({"erro": "categoria não encontrada"}, HTTPStatus.NOT_FOUND)
            else:
                self._responder(item)
        elif caminho == "/top-categorias":
            self._responder(dados["dashboard"])
        elif caminho == "/resumo":
            self._responder(dados["resumo"])
        else:
            self._responder({"erro": "caminho não encontrado"}, HTTPStatus.NOT_FOUND)

    def send_error(self, code, message=None, explain=None):
        """Erros gerados pelo próprio http.server também saem em JSON."""
        # 501 é o que o módulo usa para métodos sem do_*, ou seja, tudo menos GET
        if code == HTTPStatus.NOT_IMPLEMENTED:
            self._descartar_corpo()
            self._responder(
                {"erro": "método não permitido"},
                HTTPStatus.METHOD_NOT_ALLOWED,
                {"Allow": "GET"},
            )
        else:
            self._responder({"erro": message or HTTPStatus(code).phrase}, code)

    def _descartar_corpo(self):
        try:
            tamanho = int(self.headers.get("Content-Length", 0))
        except ValueError:
            return
        if tamanho > 0:
            self.rfile.read(min(tamanho, 65536))

    def _responder(self, conteudo, status=HTTPStatus.OK, cabecalhos=None):
        corpo = json.dumps(conteudo, ensure_ascii=False, sort_keys=True).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        for nome, valor in (cabecalhos or {}).items():
            self.send_header(nome, valor)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(corpo)


class Servidor(ThreadingHTTPServer):
    request_queue_size = 64  # fila maior que o padrão para clientes simultâneos


def criar_servidor(pasta, host="0.0.0.0", porta=8000):
    dados = carregar_dados(Path(pasta))
    servidor = Servidor((host, porta), Handler)
    servidor.dados = dados
    return servidor


def porta_valida(texto):
    try:
        porta = int(texto)
    except ValueError:
        porta = None
    if porta is None or not 1 <= porta <= 65535:
        raise argparse.ArgumentTypeError(f"porta inválida: {texto!r} (use de 1 a 65535)")
    return porta


def main():
    parser = argparse.ArgumentParser(description="API de resultados do pipeline")
    parser.add_argument("--input", required=True, help="pasta com os resultados")
    parser.add_argument("--port", type=porta_valida, default=8000, help="porta (padrão: 8000)")
    args = parser.parse_args()

    try:
        servidor = criar_servidor(args.input, porta=args.port)
    except (ErroDados, OSError) as erro:
        sys.exit(f"ERRO ao iniciar a API: {erro}")

    with servidor:
        print(f"API em http://localhost:{args.port} (Ctrl+C para encerrar)", flush=True)
        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            print("\nServidor encerrado.")


if __name__ == "__main__":
    main()