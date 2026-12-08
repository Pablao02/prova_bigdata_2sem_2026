"""Dataset do dashboard com a participação de cada categoria na receita.

Uso: python src/viz.py --input top_categories.csv --output dashboard_dataset.csv
"""
import argparse
import csv
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

CENTAVOS = Decimal("0.01")


def preparar(registros):
    """Calcula pct_share sobre a soma das receitas da entrada e ordena por rank."""
    total = sum((Decimal(r["revenue"]) for r in registros), Decimal(0))
    linhas = []
    for r in sorted(registros, key=lambda r: int(r["rank"])):
        receita = Decimal(r["revenue"])
        participacao = receita * 100 / total if total else Decimal(0)
        linhas.append(
            (
                r["category"],
                receita.quantize(CENTAVOS, ROUND_HALF_UP),
                int(r["rank"]),
                participacao.quantize(CENTAVOS, ROUND_HALF_UP),
            )
        )
    return linhas


def main():
    parser = argparse.ArgumentParser(description="Dataset para o dashboard")
    parser.add_argument("--input", required=True, help="CSV das top categorias")
    parser.add_argument("--output", required=True, help="arquivo CSV de saída")
    args = parser.parse_args()

    with open(args.input, encoding="utf-8-sig", newline="") as arquivo:
        registros = list(csv.DictReader(arquivo))

    saida = Path(args.output)
    saida.parent.mkdir(parents=True, exist_ok=True)
    with saida.open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["category", "revenue", "rank", "pct_share"])
        escritor.writerows(preparar(registros))


if __name__ == "__main__":
    main()