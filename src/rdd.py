"""Receita por usuário com a API Spark RDD.

Uso: python src/rdd.py --input events.jsonl --output revenue_by_user.csv
"""
import argparse
import csv
import json
from decimal import ROUND_HALF_UP, Decimal
from operator import add
from pathlib import Path

from pyspark import SparkContext


def ler_evento(linha):
    # parse_float=Decimal evita erros de arredondamento ao somar dinheiro
    return json.loads(linha, parse_float=Decimal)


def main():
    parser = argparse.ArgumentParser(description="Receita por usuário (RDD)")
    parser.add_argument("--input", required=True, help="arquivo JSONL de eventos")
    parser.add_argument("--output", required=True, help="arquivo CSV de saída")
    args = parser.parse_args()

    sc = SparkContext("local[*]", "revenue-by-user")
    sc.setLogLevel("WARN")

    try:
        receitas = (
            sc.textFile(args.input)
            .filter(lambda linha: linha.strip())  # ignora linhas em branco
            .map(ler_evento)
            .filter(lambda e: e.get("event_type") == "purchase")
            .map(lambda e: (int(e["user_id"]), Decimal(e["price"])))
            .reduceByKey(add)
            .sortByKey()  # chave int: ordem numérica
            .collect()
        )
    finally:
        sc.stop()

    saida = Path(args.output)
    saida.parent.mkdir(parents=True, exist_ok=True)
    with saida.open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["user_id", "revenue"])
        for user_id, total in receitas:
            escritor.writerow([user_id, total.quantize(Decimal("0.01"), ROUND_HALF_UP)])


if __name__ == "__main__":
    main()