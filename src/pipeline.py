"""Executa os estágios e consolida os indicadores.

Uso: python src/pipeline.py --input dados --output saida/pipeline_summary.json
Os arquivos intermediários são gravados na mesma pasta do resumo.
"""
import argparse
import csv
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

SRC = Path(__file__).resolve().parent
ESTAGIOS_SPARK = {'stream', 'rdd', 'sql'}
BRUTOS = [
    "events.jsonl",
    "products.json",
    "events.parquet",
    "products.parquet",
    "features.parquet",
    "reviews.jsonl",
]


class ErroPipeline(Exception):
    pass


def executar(estagio, entrada, saida):
    """Roda um estágio e confirma que ele gerou o arquivo esperado."""
    print(f"[{estagio}] executando...", flush=True)
    saida.unlink(missing_ok=True)  # impede o uso de resultado antigo
    programa = 'spark-submit' if estagio in ESTAGIOS_SPARK else sys.executable
    comando = [
        programa,
        str(SRC / f"{estagio}.py"),
        "--input", str(entrada),
        "--output", str(saida),
    ]
    codigo = subprocess.run(comando).returncode
    if codigo != 0:
        raise ErroPipeline(f"o estágio '{estagio}' falhou (código {codigo})")
    if not saida.is_file():
        raise ErroPipeline(f"o estágio '{estagio}' não gerou {saida}")


def ler_csv(caminho):
    with caminho.open(encoding="utf-8-sig", newline="") as arquivo:
        return list(csv.DictReader(arquivo))


def ler_json(caminho):
    return json.loads(caminho.read_text(encoding="utf-8-sig"))


def rodar(brutos, pasta):
    ausentes = [nome for nome in BRUTOS if not (brutos / nome).exists()]
    if ausentes:
        raise ErroPipeline(f"arquivos ausentes em {brutos}: {', '.join(ausentes)}")

    eventos = pasta / "event_counts.csv"
    produtos = pasta / "category_counts.json"
    usuarios = pasta / "revenue_by_user.csv"
    receitas = pasta / "revenue_by_category.csv"
    metricas = pasta / "metrics.json"
    sentimentos = pasta / "sentiment.csv"
    ranking = pasta / "top_categories.csv"

    executar("stream", brutos / "events.jsonl", eventos)
    executar("nosql", brutos / "products.json", produtos)
    executar("rdd", brutos / "events.jsonl", usuarios)
    executar("sql", brutos, receitas)  # o sql.py recebe a pasta
    executar("ml", brutos / "features.parquet", metricas)
    executar("nlp", brutos / "reviews.jsonl", sentimentos)
    executar("dw", receitas, ranking)

    categorias = sorted(ler_csv(ranking), key=lambda r: int(r["rank"]))
    contagem = Counter(r["sentiment"] for r in ler_csv(sentimentos))

    return {
        "event_counts": {r["event_type"]: int(r["count"]) for r in ler_csv(eventos)},
        "products_por_categoria": ler_json(produtos),
        "usuarios_com_receita": len(ler_csv(usuarios)),
        "categorias_ranqueadas": [r["category"] for r in categorias],
        "top_category": categorias[0]["category"] if categorias else None,
        "ml_accuracy": ler_json(metricas)["accuracy"],
        "sentiment_counts": {s: contagem[s] for s in ("pos", "neg", "neu")},
    }


def main():
    parser = argparse.ArgumentParser(description="Pipeline completo")
    parser.add_argument("--input", required=True, help="diretório dos dados brutos")
    parser.add_argument("--output", required=True, help="arquivo JSON do resumo")
    args = parser.parse_args()

    brutos = Path(args.input)
    saida = Path(args.output)
    try:
        if not brutos.is_dir():
            raise ErroPipeline(f"diretório de entrada não encontrado: {brutos}")
        saida.parent.mkdir(parents=True, exist_ok=True)
        saida.unlink(missing_ok=True)  # uma falha não deixa um resumo antigo
        resumo = rodar(brutos, saida.parent)
        saida.write_text(
            json.dumps(resumo, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    except ErroPipeline as erro:
        sys.exit(f"ERRO: {erro}")
    except (OSError, ValueError, KeyError, TypeError) as erro:
        sys.exit(f"ERRO ao processar os arquivos: {type(erro).__name__}: {erro}")
    print(f"Resumo gravado em {saida}")


if __name__ == "__main__":
    main()
