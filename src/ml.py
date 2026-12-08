"""Árvore de decisão para prever conversão.

Uso: python src/ml.py --input features.parquet --output metrics.json
"""
import argparse
import json
from pathlib import Path

import pandas as pd
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

# event_type_idx fica de fora, como exige o enunciado
VARIAVEIS = ["price", "price_ratio", "user_bucket"]
ALVO = "converteu"


def avaliar(dados):
    """Treina com 70% dos dados e devolve a accuracy nos 30% restantes."""
    x_treino, x_teste, y_treino, y_teste = train_test_split(
        dados[VARIAVEIS], dados[ALVO], test_size=0.3, random_state=42
    )
    modelo = DecisionTreeClassifier(random_state=42)
    modelo.fit(x_treino, y_treino)
    return round(float(accuracy_score(y_teste, modelo.predict(x_teste))), 4)


def main():
    parser = argparse.ArgumentParser(description="Classificador de conversão")
    parser.add_argument("--input", required=True, help="arquivo Parquet de features")
    parser.add_argument("--output", required=True, help="arquivo JSON de saída")
    args = parser.parse_args()

    accuracy = avaliar(pd.read_parquet(args.input))

    saida = Path(args.output)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(json.dumps({"accuracy": accuracy}) + "\n", encoding="utf-8")
    print(f"accuracy: {accuracy:.4f}")


if __name__ == "__main__":
    main()