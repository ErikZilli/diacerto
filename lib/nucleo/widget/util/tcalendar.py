"""Calendário de um mês, para escolher um dia.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from nucleo.control.taction import TAction
from nucleo.core.relogio import agora
from nucleo.widget.base.telement import TElement


class TCalendar(TElement):
    def __init__(self) -> None:
        super().__init__("div")
        self._width: Any = 400
        self._height: Any = 300
        self._month: int | None = None
        self._year: int | None = None
        self._action: TAction | None = None
        self._selected_days: list[int] = []
        self._weekend = False

    def highlight_weekend(self) -> None:
        self._weekend = True

    def set_size(self, width: Any, height: Any) -> None:
        self._width, self._height = width, height

    def set_month(self, month: Any) -> None:
        self._month = int(month)

    def set_year(self, year: Any) -> None:
        self._year = int(year)

    def get_month(self) -> int | None:
        return self._month

    def get_year(self) -> int | None:
        return self._year

    def set_action(self, action: TAction) -> None:
        """Recebe `year`, `month` e `day`."""
        self._action = action

    def select_days(self, days: Iterable[Any]) -> None:
        self._selected_days = [int(dia) for dia in days]

    def _props(self) -> dict[str, Any]:
        hoje = agora()
        return {
            "year": self._year or hoje.year,
            "month": self._month or hoje.month,
            "selected_days": self._selected_days or None,
            "highlight_weekend": self._weekend or None,
            "width": self._width,
            "height": self._height,
            "action": self._action.to_json() if self._action else None,
        }
