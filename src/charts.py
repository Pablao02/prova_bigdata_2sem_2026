"""Gera os dois gráficos e o texto explicativo.

Uso (na raiz do projeto): python src/charts.py --input dashboard_dataset.csv --output docs
Com --exemplo, os arquivos saem marcados como dados de exemplo.
"""
import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # grava PNG sem precisar de tela
import matplotlib.pyplot as plt

AZUL = "#257de0"
CORES = [AZUL, "#f47230", "#00b894", "#f2a600", "#ee7fac"]


# Nomes exibidos com acento; o CSV não é alterado
ROTULOS = {"livros": "Livros", "eletronicos": "Eletrônicos", "moda": "Moda"}


def numero(valor):
    """Formato brasileiro: 1.234,56."""
    return f"{valor:,.2f}".translate(str.maketrans(",.", ".,"))


def marcar_exemplo(figura, exemplo):
    if exemplo:
        figura.text(0.99, 0.01, "DADOS DE EXEMPLO", ha="right", color="#666666")


def grafico_barras(nomes, receitas, caminho, exemplo):
    figura, eixo = plt.subplots(figsize=(9, 5))
    barras = eixo.barh(nomes, receitas, color=AZUL, height=0.6)
    eixo.invert_yaxis()  # maior receita no topo
    eixo.bar_label(barras, labels=[numero(v) for v in receitas], padding=4)
    eixo.set_title("Receita por categoria", loc="left")
    eixo.margins(x=0.15)
    eixo.set_xlabel("Receita (R$)")
    eixo.set_ylabel("Categoria")
    eixo.xaxis.set_major_formatter(lambda v, _: numero(v))
    for lado in ("top", "right"):
        eixo.spines[lado].set_visible(False)
    marcar_exemplo(figura, exemplo)
    figura.tight_layout()
    figura.savefig(caminho, dpi=150)
    plt.close(figura)


def grafico_pizza(nomes, percentuais, caminho, exemplo):
    figura, eixo = plt.subplots(figsize=(9, 5))
    textos = iter(percentuais)  # rótulos iguais aos do CSV, sem recalcular

    def rotulo(_):
        valor = next(textos)
        return f"{numero(valor)}%" if valor >= 8 else ""

    fatias, _, _ = eixo.pie(
        percentuais,
        colors=CORES[: len(nomes)],
        startangle=90,
        counterclock=False,
        autopct=rotulo,
        wedgeprops={"edgecolor": "white", "linewidth": 2},
    )
    eixo.legend(
        fatias,
        [f"{n}: {numero(p)}%" for n, p in zip(nomes, percentuais)],
        loc="center left",
        bbox_to_anchor=(1, 0.5),
        frameon=False,
    )
    eixo.set_title("Distribuição da receita entre as categorias")
    marcar_exemplo(figura, exemplo)
    figura.tight_layout()
    figura.savefig(caminho, dpi=150)
    plt.close(figura)


def texto_explicativo(nomes, receitas, exemplo):
    def lista(itens):
        return itens[0] if len(itens) == 1 else f"{', '.join(itens[:-1])} e {itens[-1]}"

    lideres = [n for n, v in zip(nomes, receitas) if v == receitas[0]]
    if len(lideres) > 1:
        frase1 = f"{lista(lideres)} empatam na maior receita."
        frase2 = f"{lista(lideres)} têm as maiores participações na receita total."
    else:
        seguintes = [n.lower() for n in nomes[1:]]
        complemento = f", seguido por {lista(seguintes)}" if seguintes else ""
        frase1 = f"{nomes[0]} apresenta a maior receita{complemento}."
        frase2 = f"{nomes[0]} representa a maior participação na receita total."
    aviso = "> Gerado com dados de exemplo.\n\n" if exemplo else ""

    return f"""# Visualização

{aviso}## Gráfico 1: barras

**Pergunta:** Qual categoria gera mais receita?

![Receita por categoria](img/receita_por_categoria.png)

**Interpretação:** {frase1}

**Justificativa:** O gráfico de barras facilita comparar valores entre categorias.

## Gráfico 2: pizza

**Pergunta:** Como a receita está distribuída entre as categorias?

![Distribuição da receita](img/distribuicao_receita.png)

**Interpretação:** {frase2}

**Justificativa:** O gráfico de pizza permite visualizar a proporção de cada categoria no total.
"""


def main():
    parser = argparse.ArgumentParser(description="Gráficos de receita")
    parser.add_argument("--input", required=True, help="dashboard_dataset.csv")
    parser.add_argument("--output", required=True, help="pasta de documentação")
    parser.add_argument("--exemplo", action="store_true", help="marca como dados de exemplo")
    args = parser.parse_args()

    with open(args.input, encoding="utf-8-sig", newline="") as arquivo:
        dados = sorted(csv.DictReader(arquivo), key=lambda r: int(r["rank"]))
    nomes = [ROTULOS.get(r["category"], r["category"]) for r in dados]
    receitas = [float(r["revenue"]) for r in dados]
    percentuais = [float(r["pct_share"]) for r in dados]
    if not 1 <= len(dados) <= len(CORES) or min(receitas) < 0 or sum(receitas) <= 0:
        raise SystemExit("esperado: de 1 a 5 categorias com receita total positiva")

    docs = Path(args.output)
    imagens = docs / "img"
    imagens.mkdir(parents=True, exist_ok=True)
    grafico_barras(nomes, receitas, imagens / "receita_por_categoria.png", args.exemplo)
    grafico_pizza(nomes, percentuais, imagens / "distribuicao_receita.png", args.exemplo)
    (docs / "visualizacao.md").write_text(
        texto_explicativo(nomes, receitas, args.exemplo), encoding="utf-8"
    )


if __name__ == "__main__":
    main()