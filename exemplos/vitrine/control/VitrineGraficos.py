from collections import defaultdict
from typing import Any

from exemplos.vitrine.dados_vitrine import PACOTES, VENDEDORES
from exemplos.vitrine.model.Venda import Venda
from nucleo.control import TPage
from nucleo.database import TRepository, TTransaction
from nucleo.widget.chart import TBarChart, TLineChart, TNumericIndicator, TPieChart
from nucleo.wrapper import BootstrapFormBuilder


class VitrineGraficos(TPage):
    """Indicadores e gráficos com a soma das vendas do banco."""

    def __init__(self, param: Any = None) -> None:
        super().__init__()
        self.set_page_title("Gráficos e indicadores")
        with TTransaction.open("exemplo"):
            vendas = TRepository(Venda).load()
        meses = sorted({venda.data[:7] for venda in vendas})
        rotulos = [f"{mes[5:]}/{mes[:4]}" for mes in meses]
        soma: dict[tuple[str, str], float] = defaultdict(float)
        for venda in vendas:
            for chave in (
                ("mes", venda.data[:7]),
                ("pacote", venda.pacote),
                (venda.vendedor, venda.data[:7]),
            ):
                soma[chave] += float(venda.valor)
        total = sum(float(venda.valor) for venda in vendas)

        numeros = []
        for titulo, valor, icone, cor, dinheiro in (
            ("Receita", total, "fas:sack-dollar", "#1d7f50", True),
            ("Vendas", len(vendas), "fas:cart-shopping", "#2b6cb0", False),
            ("Venda média", total / max(len(vendas), 1), "fas:scale-balanced", "#7b3fa0", True),
        ):
            numero = TNumericIndicator()
            numero.set_title(titulo)
            numero.set_icon(icone)
            numero.set_color(cor)
            numero.set_numeric_mask(2 if dinheiro else 0, ",", ".")
            if dinheiro:
                numero.set_number_prefix("R$ ")
            numero.set_value(round(valor, 2))
            numeros.append(numero)

        barras, linhas, pizza = TBarChart(), TLineChart(), TPieChart()
        barras.set_title("Vendas por responsável")
        barras.set_x_labels(rotulos)
        for vendedor in VENDEDORES:
            barras.add_dataset(vendedor, [round(soma[vendedor, mes], 2) for mes in meses])
        linhas.set_title("Receita por mês")
        linhas.set_x_labels(rotulos)
        linhas.add_dataset("Receita", [round(soma["mes", mes], 2) for mes in meses])
        pizza.set_title("Receita por pacote")
        pizza.enable_donut()
        for pacote in PACOTES:
            pizza.add_slice(pacote, round(soma["pacote", pacote], 2))
        for grafico in (barras, linhas, pizza):
            grafico.set_height(280)
            grafico.set_numeric_mask(2, ",", ".")
            grafico.set_number_prefix("R$ ")

        grade = BootstrapFormBuilder("form_vitrine_graficos")
        for linha in (numeros, [linhas, barras], [pizza]):
            grade.add_fields(*[[peca] for peca in linha]).layout = [f"col-sm-{12 // len(linha)}"] * len(linha)
        self.add(grade)
