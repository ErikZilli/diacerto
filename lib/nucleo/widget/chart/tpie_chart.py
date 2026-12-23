"""Gráfico de pizza e rosca.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.widget.chart.tchart_base import TChartBase, numero


class TPieChart(TChartBase):
    def __init__(self) -> None:
        super().__init__()
        self._slices: dict[str, Any] = {}
        self._donut = False
        self._center: dict[str, str] | None = None

    def add_slice(self, name: str, value: Any) -> None:
        self._slices[name] = numero(value)

    def enable_donut(self) -> None:
        self._donut = True

    def set_center(self, value: str, label: str = "") -> None:
        """Texto no meio da rosca, no lugar do total."""
        self._center = {"value": value, "label": label}

    def _props(self) -> dict[str, Any]:
        fatias = [{"name": nome, "value": valor} for nome, valor in self._slices.items()]
        return {**super()._props(), "slices": fatias, "donut": self._donut or None, "center": self._center}
