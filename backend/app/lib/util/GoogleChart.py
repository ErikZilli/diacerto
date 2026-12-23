"""Os modelos google_*_chart da origem, desenhados pelos gráficos do Núcleo.

A tabela é a mesma do Google Charts: a primeira linha tem os títulos e as outras, o rótulo e os valores.
Nada é carregado de fora.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError
from nucleo.widget.chart import TBarChart, TLineChart, TPieChart
from nucleo.widget.template import THtmlRenderer

_MODELO = Path(__file__).resolve().parents[2] / "resources" / "google_chart.html"


class GoogleChart:
    @staticmethod
    def create(
        kind: str, data: Sequence[Sequence[Any]], title: str = "", ytitle: str = "", height: Any = None
    ) -> THtmlRenderer:
        """`kind`: `bar` (deitado), `column`, `line` ou `pie`."""
        if len(data) < 1 or len(data[0]) < 2 or any(len(linha) != len(data[0]) for linha in data):
            raise _invalido(data)
        titulos, linhas = data[0], data[1:]
        grafico: TLineChart | TPieChart
        if kind == "pie":
            grafico = TPieChart()
            for linha in linhas:
                grafico.add_slice(str(linha[0]), linha[1])
        elif kind in ("bar", "column", "line"):
            grafico = TLineChart() if kind == "line" else TBarChart()
            if kind == "bar" and isinstance(grafico, TBarChart):
                grafico.make_horizontal()
            grafico.set_x_labels(linha[0] for linha in linhas)
            for coluna, nome in enumerate(titulos[1:], start=1):
                grafico.add_dataset(str(nome), (linha[coluna] for linha in linhas))
            if ytitle:
                grafico.set_y_label(ytitle)
        else:
            raise _invalido(kind)
        if title:
            grafico.set_title(title)
        if altura := re.match(r"\d+", str(height or "")):
            grafico.set_height(int(altura[0]))
        return THtmlRenderer.create(_MODELO, {"chart": grafico})


def _invalido(valor: Any) -> NucleoError:
    return NucleoError(AdiantiCoreTranslator.translate("Invalid parameter (^1) in ^2", valor, "GoogleChart"))
