"""Receita por categoria com Spark SQL.

Uso: python src/sql.py --input pasta_dos_dados --output revenue_by_category.csv
A pasta de entrada deve conter events.parquet e products.parquet.
"""
import argparse
import csv
from pathlib import Path

from pyspark.sql import SparkSession

CONSULTA = """
    SELECT
        p.category,
        CAST(SUM(CAST(e.price AS DECIMAL(18, 4))) AS DECIMAL(18, 2)) AS revenue
    FROM events AS e
    JOIN products AS p
        ON e.product_id = p.product_id
    WHERE e.event_type = 'purchase'
    GROUP BY p.category
    ORDER BY p.category ASC
"""


def main():
    parser = argparse.ArgumentParser(description="Receita por categoria (Spark SQL)")
    parser.add_argument("--input", required=True, help="pasta com os arquivos Parquet")
    parser.add_argument("--output", required=True, help="arquivo CSV de saída")
    args = parser.parse_args()
    entrada = Path(args.input)

    spark = (
        SparkSession.builder.appName("revenue-by-category")
        .master("local[*]")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")

    try:
        spark.read.parquet(str(entrada / "events.parquet")).createOrReplaceTempView("events")
        spark.read.parquet(str(entrada / "products.parquet")).createOrReplaceTempView("products")
        linhas = spark.sql(CONSULTA).collect()
    finally:
        spark.stop()

    saida = Path(args.output)
    saida.parent.mkdir(parents=True, exist_ok=True)
    with saida.open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["category", "revenue"])
        escritor.writerows((linha["category"], linha["revenue"]) for linha in linhas)


if __name__ == "__main__":
    main()