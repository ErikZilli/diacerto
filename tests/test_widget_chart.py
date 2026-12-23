"""Gráficos: o JSON da seção 17 do contrato."""

from __future__ import annotations

from decimal import Decimal

import pytest

from nucleo.core.adianti_application_config import AdiantiApplicationConfig
from nucleo.core.excecoes import NucleoError
from nucleo.core.json_contrato import para_json
from nucleo.widget.chart import TBarChart, TChartBase, TLineChart, TNumericIndicator, TPieChart

MASCARA = {"decimals": 2, "decimal_separator": ",", "thousand_separator": "."}


def test_barras() -> None:
    grafico = TBarChart()
    grafico.set_title("Receita")
    grafico.set_height(300)
    grafico.set_number_prefix("R$")
    grafico.set_x_labels(["Jan", "Fev"])
    grafico.set_y_label("Valor")
    grafico.add_dataset("Pix", [Decimal("10.50"), None])
    grafico.add_dataset("Cartão", [3, 4.5])
    grafico.make_horizontal()
    grafico.make_stack()
    assert para_json(grafico.show()) == {
        "type": "TBarChart",
        "props": {
            "title": "Receita",
            "height": 300,
            "number_prefix": "R$",
            "numeric_mask": MASCARA,
            "x_labels": ["Jan", "Fev"],
            "y_label": "Valor",
            "datasets": [{"name": "Pix", "data": ["10.50", None]}, {"name": "Cartão", "data": [3, 4.5]}],
            "horizontal": True,
            "stack": True,
        },
    }


def test_linhas_com_o_minimo() -> None:
    grafico = TLineChart()
    grafico.set_x_labels(["Jan"])
    grafico.add_dataset("Novos", [1])
    assert para_json(grafico.show()) == {
        "type": "TLineChart",
        "props": {
            "height": 400,
            "numeric_mask": MASCARA,
            "x_labels": ["Jan"],
            "datasets": [{"name": "Novos", "data": [1]}],
        },
    }


def test_pizza() -> None:
    grafico = TPieChart()
    grafico.set_numeric_mask(0, ",", ".")
    grafico.add_slice("Pix", 26)
    grafico.add_slice("Boleto", 6)
    grafico.enable_donut()
    assert para_json(grafico.show()) == {
        "type": "TPieChart",
        "props": {
            "height": 400,
            "numeric_mask": {**MASCARA, "decimals": 0},
            "slices": [{"name": "Pix", "value": 26}, {"name": "Boleto", "value": 6}],
            "donut": True,
        },
    }


def test_indicador() -> None:
    indicador = TNumericIndicator()
    indicador.set_title("Clientes")
    indicador.set_value(Decimal("603"))
    indicador.set_icon("fas:users")
    indicador.set_color("url(x)")
    assert para_json(indicador.show()) == {
        "type": "TNumericIndicator",
        "props": {"title": "Clientes", "numeric_mask": MASCARA, "value": "603", "icon": "fas:users"},
    }
    indicador.set_color("#1d7f50")
    assert indicador.show()["props"]["color"] == "#1d7f50"  # type: ignore[index]


def test_cores() -> None:
    AdiantiApplicationConfig.load({"general": {"debug": "1"}, "palettes": {"marca": ["#111", "#222"]}})
    grafico = TPieChart()
    assert grafico.get_colors() == TChartBase.COLORS
    grafico.set_palette("nao_existe")
    assert "colors" not in grafico.show()["props"]  # type: ignore[index]
    grafico.set_palette("marca")
    assert grafico.show()["props"]["colors"] == ["#111", "#222"]  # type: ignore[index]
    grafico.set_colors(["red", "expression(1)"])
    assert grafico.get_colors() == ["red"]


def test_dados_guardados_e_valor_que_nao_e_numero() -> None:
    grafico = TBarChart()
    grafico.set_metadata("campo", "valor")
    assert (grafico.get_metadata("campo"), grafico.get_metadata("outro")) == ("valor", None)
    for ruim in ("dez", float("nan"), [1]):
        with pytest.raises(NucleoError):
            grafico.add_dataset("x", [ruim])
