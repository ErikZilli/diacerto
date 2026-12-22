"""Gráfico de barras.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.widget.chart.tline_chart import TLineChart


class TBarChart(TLineChart):
    def __init__(self) -> None:
        super().__init__()
        self._horizontal = False
        self._stack = False

    def make_horizontal(self) -> None:
        self._horizontal = True

    def make_stack(self) -> None:
        self._stack = True

    def _props(self) -> dict[str, Any]:
        return {**super()._props(), "horizontal": self._horizontal or None, "stack": self._stack or None}
