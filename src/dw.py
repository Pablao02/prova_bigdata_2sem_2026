"""Ranking das categorias com maior receita.

Uso: python src/dw.py --input revenue_by_category.csv --output top_categories.csv
"""
import argparse
import csv
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

TOP_N = 5


def ranquear(registros):
    """Ordena por receita decrescente e categoria crescente; numera a partir de 1."""
    ordenados = sorted(registros, key=lambda r: (-r[1], r[0]))
    return [
        (categoria, receita.quantize(Decimal("0.01"), ROUND_HALF_UP), posicao)
        for posicao, (categoria, receita) in enumerate(ordenados[:TOP_N], start=1)
    ]


def main():
    parser = argparse.ArgumentParser(description="Top categorias por receita")
    parser.add_argument("--input", required=True, help="CSV de receita por categoria")
    parser.add_argument("--output", required=True, help="arquivo CSV de saída")
    args = parser.parse_args()

    with open(args.input, encoding="utf-8-sig", newline="") as arquivo:
        registros = [
            (linha["category"], Decimal(linha["revenue"]))
            for linha in csv.DictReader(arquivo)
        ]

    saida = Path(args.output)
    saida.parent.mkdir(parents=True, exist_ok=True)
    with saida.open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["category", "revenue", "rank"])
        escritor.writerows(ranquear(registros))


if __name__ == "__main__":
    main()