"""WordCount no modelo MapReduce, com processos paralelos.

Uso: python wordcount.py --input titles.txt --output resultado.csv
"""
import argparse
import csv
import zlib
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

NUM_MAPPERS = 3
NUM_REDUCERS = 2


def map_phase(linhas):
    """Map: emite (palavra, 1) para cada palavra do bloco de linhas."""
    return [
        (palavra, 1)
        for linha in linhas
        for palavra in linha.split()
    ]


def shuffle_phase(saidas_map):
    """Shuffle/Sort: envia cada palavra a um único reducer e agrupa os valores."""
    particoes = [defaultdict(list) for _ in range(NUM_REDUCERS)]
    for pares in saidas_map:
        for palavra, valor in pares:
            destino = zlib.crc32(palavra.encode("utf-8")) % NUM_REDUCERS
            particoes[destino][palavra].append(valor)
    return [sorted(p.items()) for p in particoes]


def reduce_phase(particao):
    """Reduce: soma os valores de cada palavra."""
    return [(palavra, sum(valores)) for palavra, valores in particao]


def ordenar(contagens):
    """Critério: maior frequência primeiro; empate em ordem alfabética."""
    return sorted(contagens, key=lambda item: (-item[1], item[0]))


def main():
    parser = argparse.ArgumentParser(description="WordCount MapReduce")
    parser.add_argument("--input", required=True, help="arquivo de entrada")
    parser.add_argument("--output", required=True, help="arquivo de saída")
    args = parser.parse_args()

    linhas = Path(args.input).read_text(encoding="utf-8-sig").splitlines()
    blocos = [linhas[i::NUM_MAPPERS] for i in range(NUM_MAPPERS)]

    with Pool(max(NUM_MAPPERS, NUM_REDUCERS)) as pool:
        saidas_map = pool.map(map_phase, blocos)
        for i, pares in enumerate(saidas_map):
            print(f"[MAP {i}] {len(pares)} pares, ex.: {pares[:3]}")

        particoes = shuffle_phase(saidas_map)
        for i, particao in enumerate(particoes):
            print(f"[SHUFFLE -> reducer {i}] {len(particao)} palavras, ex.: {particao[:3]}")

        saidas_reduce = pool.map(reduce_phase, particoes)
        for i, parcial in enumerate(saidas_reduce):
            print(f"[REDUCE {i}] ex.: {parcial[:3]}")

    resultado = ordenar([item for parcial in saidas_reduce for item in parcial])

    saida = Path(args.output)
    saida.parent.mkdir(parents=True, exist_ok=True)
    with saida.open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["word", "count"])
        escritor.writerows(resultado)
    print(f"{len(resultado)} palavras gravadas em {saida}")


if __name__ == "__main__":
    main()