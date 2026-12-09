"""Raw -> Silver (com quarentena) -> Gold. Roda no spark-submit local e no Glue 4.0.

Uso: spark-submit job.py --events <arquivo> --products <arquivo> --output <pasta>
"""
import argparse

from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F

CAMPOS = ["event_id", "user_id", "product_id", "event_type", "price", "ts"]
TIPOS = ["view", "add_to_cart", "purchase"]


def classificar(brutos):
    """Marca o motivo de rejeição (nulo quando o registro é válido)."""
    nulo = F.lit(False)
    for campo in CAMPOS:
        nulo = nulo | F.col(campo).isNull() | (F.trim(F.col(campo)) == "")
    preco = F.col("price").cast("decimal(18,4)")
    inteiros = (
        F.col("user_id").rlike("^[0-9]+$")
        & F.col("product_id").rlike("^[0-9]+$")
        & F.col("ts").rlike("^[0-9]+$")
    )
    return brutos.withColumn(
        "motivo",
        F.when(F.col("_corrupt_record").isNotNull(), "json_invalido")
        .when(nulo, "campo_obrigatorio_nulo")
        .when(~inteiros, "tipo_de_dado_invalido")
        .when(~F.col("event_type").isin(TIPOS), "tipo_evento_invalido")
        .when(preco.isNull() | (preco <= 0), "preco_invalido"),
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--events", required=True)
    parser.add_argument("--products", required=True)
    parser.add_argument("--output", required=True)
    args, _ = parser.parse_known_args()  # o Glue envia argumentos extras
    saida = args.output.rstrip("/")

    spark = SparkSession.builder.appName("mercadofacil-lakehouse").getOrCreate()
    spark.conf.set("spark.sql.session.timeZone", "UTC")

    esquema = ", ".join(f"{c} STRING" for c in CAMPOS + ["_corrupt_record"])
    brutos = spark.read.schema(esquema).json(args.events).cache()
    marcados = classificar(brutos)

    # entre os válidos, mantém uma ocorrência de cada event_id
    janela = Window.partitionBy("event_id").orderBy(F.col("ts").cast("long"), "user_id", "product_id", "event_type", "price")
    validos = marcados.where("motivo IS NULL").withColumn("n", F.row_number().over(janela))
    duplicados = validos.where("n > 1").withColumn("motivo", F.lit("event_id_duplicado")).drop("n")
    rejeitados = marcados.where("motivo IS NOT NULL").unionByName(duplicados)

    eventos = validos.where("n = 1").select(
        "event_id",
        F.col("user_id").cast("long").alias("user_id"),
        F.col("product_id").cast("long").alias("product_id"),
        "event_type",
        F.col("price").cast("decimal(18,4)").alias("price"),
        F.col("ts").cast("long").cast("timestamp").alias("event_time"),
    ).withColumn("dt", F.to_date("event_time"))

    produtos = (
        spark.read.option("multiLine", True).json(args.products)
        .select(F.col("product_id").cast("long").alias("product_id"), "category", "brand", "title")
        .dropDuplicates(["product_id"])
    )

    eventos.write.mode("overwrite").partitionBy("dt").parquet(f"{saida}/silver/events")
    produtos.write.mode("overwrite").parquet(f"{saida}/silver/products")
    rejeitados.write.mode("overwrite").parquet(f"{saida}/quarantine/events")

    base = eventos.join(produtos, "product_id")
    receita = F.sum(F.when(F.col("event_type") == "purchase", F.col("price")))

    (
        base.where("event_type = 'purchase'").groupBy("category")
        .agg(F.sum("price").cast("decimal(18,2)").alias("revenue"))
        .coalesce(1).write.mode("overwrite").parquet(f"{saida}/gold/receita_por_categoria")
    )
    contar = lambda tipo: F.count(F.when(F.col("event_type") == tipo, 1))
    (
        base.groupBy("category")
        .agg(
            contar("view").alias("views"),
            contar("add_to_cart").alias("add_to_cart"),
            contar("purchase").alias("purchases"),
            receita.cast("decimal(18,2)").alias("revenue"),
        )
        .withColumn("compras_por_view", F.when(F.col("views") > 0, F.round(F.col("purchases") / F.col("views"), 4)))
        .coalesce(1).write.mode("overwrite").parquet(f"{saida}/gold/funil_por_categoria")
    )

    print(f"RESUMO lidos={brutos.count()} validos={eventos.count()} rejeitados={rejeitados.count()}")
    rejeitados.groupBy("motivo").count().orderBy("motivo").show(truncate=False)


if __name__ == "__main__":
    main()
