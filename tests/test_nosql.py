"""Testes da etapa NoSQL.

Uso (na raiz do projeto): python -m unittest discover -s tests -v
"""
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from nosql import (  # noqa: E402
    count_by_category,
    parse_document,
    parse_documents,
    print_document,
    print_documents,
)

ALFABETO = 'abcXYZ019 ,;"\'\\/{}[]:çãé€😀\n\r\t'


def texto(rng, minimo=0):
    return "".join(rng.choice(ALFABETO) for _ in range(rng.randint(minimo, 12)))


def valor(rng, nivel=0):
    geradores = [
        lambda: None,
        lambda: rng.choice([True, False]),
        lambda: rng.randint(-10**12, 10**12),
        lambda: rng.uniform(-1e6, 1e6),
        lambda: texto(rng),
    ]
    if nivel < 2:
        geradores += [
            lambda: [valor(rng, nivel + 1) for _ in range(rng.randint(0, 3))],
            lambda: {texto(rng): valor(rng, nivel + 1) for _ in range(rng.randint(0, 3))},
        ]
    return rng.choice(geradores)()


def documento(rng):
    doc = {texto(rng): valor(rng) for _ in range(rng.randint(0, 5))}
    doc["category"] = texto(rng, minimo=1)
    doc["product_id"] = rng.randint(1, 10**9)
    doc["price"] = rng.uniform(0, 1e6)
    return doc


class TesteNoSQL(unittest.TestCase):
    def test_round_trip(self):
        """Para todo documento d com tipos já normalizados: parse(print(d)) == d."""
        rng = random.Random(42)  # semente fixa: falhas são reproduzíveis
        for _ in range(1000):
            doc = documento(rng)
            linha = print_document(doc)
            self.assertNotIn("\n", linha)
            self.assertEqual(parse_document(linha), doc)

    def test_round_trip_array(self):
        rng = random.Random(7)
        for _ in range(100):
            docs = [documento(rng) for _ in range(rng.randint(0, 5))]
            self.assertEqual(parse_documents(print_documents(docs)), docs)

    def test_normalizacao_e_ordem(self):
        doc = parse_document('{"title": "t", "price": "10", "cor": "azul", "brand": "b", "category": "a", "product_id": "7"}')
        self.assertEqual(list(doc), ["product_id", "category", "brand", "price", "title", "cor"])
        self.assertIs(type(doc["product_id"]), int)
        self.assertIs(type(doc["price"]), float)
        self.assertEqual(
            print_document(doc),
            '{"product_id": 7, "category": "a", "brand": "b", "price": 10.0, "title": "t", "cor": "azul"}',
        )

    def test_agregacao(self):
        docs = [{"category": c} for c in ["livros", "games", "livros"]]
        self.assertEqual(count_by_category(docs), [("games", 1), ("livros", 2)])

    def test_entradas_invalidas(self):
        for entrada in [
            "[]",
            "{}",
            "{",
            '{"category": ""}',
            '{"product_id": 1, "price": 1, "category": "a", "category": "b"}',
            '{"product_id": 1, "price": NaN, "category": "a"}',
            '{"product_id": 1, "price": "inf", "category": "a"}',
            '{"product_id": 1.5, "price": 1, "category": "a"}',
            '{"product_id": true, "price": 1, "category": "a"}',
            '{"price": 1, "category": "a"}',
        ]:
            with self.subTest(entrada=entrada), self.assertRaises(ValueError):
                parse_document(entrada)


if __name__ == "__main__":
    unittest.main()