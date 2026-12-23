"""Gráfico de linhas.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from nucleo.widget.chart.tchart_base import TChartBase, numero


class TLineChart(TChartBase):
    def __init__(self) -> None:
        super().__init__()
        self._x_labels: list[Any] = []
        self._y_label: str | None = None
        self._datasets: dict[str, list[Any]] = {}

    def set_x_labels(self, labels: Iterable[Any]) -> None:
        self._x_labels = list(labels)

    def set_y_label(self, label: str) -> None:
        self._y_label = label

    def add_dataset(self, name: str, data: Iterable[Any]) -> None:
        """Um valor por rótulo, na mesma ordem. None é "sem dado"."""
        self._datasets[name] = [numero(valor) for valor in data]

    def _props(self) -> dict[str, Any]:
        return {
            **super()._props(),
            "x_labels": self._x_labels,
            "y_label": self._y_label,
            "datasets": [{"name": nome, "data": dados} for nome, dados in self._datasets.items()],
        }
