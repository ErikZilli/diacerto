"""Peças dos painéis: números e gráficos em linhas iguais.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from nucleo.widget.chart import TBarChart, TNumericIndicator
from nucleo.wrapper import BootstrapFormBuilder


def numero(titulo: str, valor: float, icone: str, cor: str, casas: int = 0) -> TNumericIndicator:
    indicador = TNumericIndicator()
    indicador.set_title(titulo)
    indicador.set_icon(icone)
    indicador.set_color(cor)
    indicador.set_numeric_mask(casas, ",", ".")
    indicador.set_value(valor)
    return indicador


def barras(
    titulo: str, rotulos: Sequence[str], serie: str, valores: Sequence[float], casas: int = 0
) -> TBarChart:
    grafico = TBarChart()
    grafico.set_title(titulo)
    grafico.set_height(300)
    grafico.set_numeric_mask(casas, ",", ".")
    grafico.set_x_labels(list(rotulos))
    grafico.add_dataset(serie, list(valores))
    return grafico


def grade(*linhas: Sequence[Any]) -> BootstrapFormBuilder:
    """Cada linha divide a largura por igual."""
    quadro = BootstrapFormBuilder("form_painel")
    for linha in linhas:
        quadro.add_fields(*[[peca] for peca in linha]).layout = [f"col-sm-{12 // len(linha)}"] * len(linha)
    return quadro
