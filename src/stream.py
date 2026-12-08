"""Contagem de eventos por tipo com Spark Structured Streaming.

Uso: python src/stream.py --input events.jsonl --output event_counts.csv
"""
import argparse
import csv
import tempfile
from itertools import islice
from pathlib import Path

from pyspark.sql import SparkSession

LINHAS_POR_LOTE = 1000


def preparar_fonte(entrada, pasta):
    """Divide a entrada em partes, pois o Spark consome arquivos de uma pasta."""
    with open(entrada, encoding="utf-8-sig") as arquivo:
        parte = 0
        while linhas := list(islice(arquivo, LINHAS_POR_LOTE)):
            destino = pasta / f"parte-{parte:06d}.jsonl"
            destino.write_text("".join(linhas), encoding="utf-8")
            parte += 1


def gravar_csv(saida, linhas):
    with open(saida, "w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["event_type", "count"])
        escritor.writerows(linhas)


def main():
    parser = argparse.ArgumentParser(description="Contagem de eventos em streaming")
    parser.add_argument("--input", required=True, help="arquivo JSONL de eventos")
    parser.add_argument("--output", required=True, help="arquivo CSV de saída")
    args = parser.parse_args()

    saida = Path(args.output)
    saida.parent.mkdir(parents=True, exist_ok=True)

    spark = (
        SparkSession.builder.appName("event-counts")
        .master("local[*]")
        .config("spark.sql.shuffle.partitions", "4")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")

    try:
        with tempfile.TemporaryDirectory() as temp:
            fonte = Path(temp) / "fonte"
            fonte.mkdir()
            preparar_fonte(args.input, fonte)
            gravar_csv(saida, [])  # garante o cabeçalho se não houver eventos

            eventos = (
                spark.readStream.schema("event_type STRING")
                .option("mode", "FAILFAST")  # JSON inválido interrompe a execução
                .option("maxFilesPerTrigger", 1)  # uma parte por micro-lote
                .json(fonte.as_uri())
            )
            contagens = (
                eventos.where("event_type IS NOT NULL").groupBy("event_type").count()
            )

            def salvar(lote, id_lote):
                linhas = sorted((r["event_type"], r["count"]) for r in lote.collect())
                gravar_csv(saida, linhas)
                print(f"[micro-lote {id_lote}] {sum(n for _, n in linhas)} eventos acumulados")

            consulta = (
                contagens.writeStream.outputMode("complete")
                .foreachBatch(salvar)
                .option("checkpointLocation", (Path(temp) / "checkpoint").as_uri())
                .trigger(availableNow=True)
                .start()
            )
            consulta.awaitTermination()
    finally:
        spark.stop()


if __name__ == "__main__":
    main()