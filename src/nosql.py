"""Produtos em modelo de documentos, com contagem por categoria.

Uso: python src/nosql.py --input products.json --output category_counts.json
"""
import argparse
import json
import math
from collections import Counter
from pathlib import Path

# Ordem exigida pelo enunciado; campos extras vêm depois, na ordem original
ORDEM_CAMPOS = ("product_id", "category", "brand", "price", "title")


def _para_inteiro(valor):
    if isinstance(valor, str):
        return int(valor)
    if type(valor) is int or (type(valor) is float and valor.is_integer()):
        return int(valor)
    raise ValueError(f"'product_id' inválido: {valor!r}")


def _para_float(valor):
    if type(valor) in (int, float, str):
        try:
            numero = float(valor)
        except OverflowError:
            numero = math.inf
        if math.isfinite(numero):
            return numero
    raise ValueError(f"'price' inválido: {valor!r}")


def normalize_document(documento):
    """Converte os tipos e coloca os campos na ordem exigida."""
    for campo in ("product_id", "price"):
        if campo not in documento:
            raise ValueError(f"campo '{campo}' ausente")
    normalizado = {c: documento[c] for c in ORDEM_CAMPOS if c in documento}
    normalizado.update((c, v) for c, v in documento.items() if c not in normalizado)
    normalizado["product_id"] = _para_inteiro(documento["product_id"])
    normalizado["price"] = _para_float(documento["price"])
    return normalizado


def _sem_chaves_repetidas(pares):
    documento = dict(pares)
    if len(documento) != len(pares):
        raise ValueError("documento com chave repetida")
    return documento


def _rejeitar_constante(valor):
    raise ValueError(f"valor não permitido em JSON: {valor}")


def _ler_json(texto):
    return json.loads(
        texto,
        object_pairs_hook=_sem_chaves_repetidas,
        parse_constant=_rejeitar_constante,
    )


def _validar(documento):
    if not isinstance(documento, dict):
        raise ValueError("cada produto deve ser um objeto JSON")
    categoria = documento.get("category")
    if not isinstance(categoria, str) or not categoria:
        raise ValueError("campo 'category' ausente ou inválido")
    return normalize_document(documento)


def parse_document(texto):
    """Parser de um produto: texto JSON -> documento normalizado."""
    return _validar(_ler_json(texto))


def parse_documents(texto):
    """Parser do arquivo: array JSON -> lista de documentos normalizados."""
    dados = _ler_json(texto)
    if not isinstance(dados, list):
        raise ValueError("a entrada deve ser um array JSON de produtos")
    documentos = []
    for numero, item in enumerate(dados, start=1):
        try:
            documentos.append(_validar(item))
        except ValueError as erro:
            raise ValueError(f"produto {numero}: {erro}") from erro
    return documentos


def print_document(documento):
    """Printer de um produto: documento -> uma linha de JSON."""
    return json.dumps(normalize_document(documento), ensure_ascii=False, allow_nan=False)


def print_documents(documentos):
    """Printer do arquivo: lista de documentos -> array JSON."""
    return json.dumps(
        [normalize_document(d) for d in documentos],
        ensure_ascii=False,
        allow_nan=False,
        indent=2,
    )


def load_documents(caminho):
    return parse_documents(Path(caminho).read_text(encoding="utf-8-sig"))


def count_by_category(documentos):
    """Agregação: equivale a um $group por categoria seguido de $sort."""
    return sorted(Counter(d["category"] for d in documentos).items())


def main():
    parser = argparse.ArgumentParser(description="Contagem de produtos por categoria")
    parser.add_argument("--input", required=True, help="arquivo JSON com um array de produtos")
    parser.add_argument("--output", required=True, help="arquivo JSON de saída")
    args = parser.parse_args()

    contagens = count_by_category(load_documents(args.input))

    saida = Path(args.output)
    saida.parent.mkdir(parents=True, exist_ok=True)
    with saida.open("w", encoding="utf-8") as arquivo:
        # contagens já vem ordenada, e o dict preserva a ordem de inserção
        json.dump(dict(contagens), arquivo, ensure_ascii=False, indent=2, sort_keys=True)


if __name__ == "__main__":
    main()