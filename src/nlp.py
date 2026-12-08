"""Contagem de tokens e sentimento por léxico.

Uso: python src/nlp.py --input reviews.jsonl --output sentiment.csv
"""
import argparse
import csv
import json
from pathlib import Path

CAMPO_TEXTO = "text"  # ajuste se o arquivo usar outro nome

POSITIVOS = frozenset(
    "excelente adorei recomendo otima rapida satisfeito perfeito funcionou "
    "bem gostei muito bastante super qualidade".split()
)
NEGATIVOS = frozenset(
    "pessimo quebrou nao ruim defeito horrivel decepcionado fraco perda".split()
)


def analisar(texto):
    """Devolve (quantidade de tokens, sentimento). Cada ocorrência conta."""
    tokens = texto.split()
    positivos = sum(token in POSITIVOS for token in tokens)
    negativos = sum(token in NEGATIVOS for token in tokens)
    if positivos > negativos:
        sentimento = "pos"
    elif negativos > positivos:
        sentimento = "neg"
    else:
        sentimento = "neu"
    return len(tokens), sentimento


def main():
    parser = argparse.ArgumentParser(description="Sentimento de avaliações")
    parser.add_argument("--input", required=True, help="arquivo JSONL de avaliações")
    parser.add_argument("--output", required=True, help="arquivo CSV de saída")
    args = parser.parse_args()

    linhas = []
    with open(args.input, encoding="utf-8-sig") as arquivo:
        for linha in arquivo:
            if linha.strip():
                avaliacao = json.loads(linha)
                linhas.append(
                    (avaliacao["review_id"], *analisar(avaliacao[CAMPO_TEXTO]))
                )
    linhas.sort(key=lambda item: item[0])

    saida = Path(args.output)
    saida.parent.mkdir(parents=True, exist_ok=True)
    with saida.open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["review_id", "tokens", "sentiment"])
        escritor.writerows(linhas)


if __name__ == "__main__":
    main()