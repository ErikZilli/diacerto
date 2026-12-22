"""Número em destaque.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.util.endereco import cor_segura
from nucleo.widget.chart.tchart_base import TChartBase, numero


class TNumericIndicator(TChartBase):
    def __init__(self) -> None:
        super().__init__()
        self._height = None
        self._value: Any = None
        self._icon: str | None = None
        self._color: str | None = None

    def set_value(self, value: Any) -> None:
        self._value = numero(value)

    def set_icon(self, icon: str) -> None:
        self._icon = icon

    def set_color(self, color: str) -> None:
        self._color = color

    def _props(self) -> dict[str, Any]:
        cor = cor_segura(self._color)
        return {**super()._props(), "value": self._value, "icon": self._icon, "color": cor}
