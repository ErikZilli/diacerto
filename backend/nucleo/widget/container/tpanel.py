"""Componentes em posição fixa, em pixels.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.widget.base.telement import TElement, desenhar


class TPanel(TElement):
    def __init__(self, width: Any, height: Any) -> None:
        super().__init__("div")
        self._width, self._height = width, height
        self._items: list[tuple[Any, int, int]] = []

    def set_size(self, width: Any, height: Any) -> None:
        self._width, self._height = width, height

    def get_size(self) -> tuple[Any, Any]:
        return self._width, self._height

    def put(self, widget: Any, col: int, row: int) -> None:
        self._items.append((widget, col, row))

    def _props(self) -> dict[str, Any]:
        return {
            "width": self._width,
            "height": self._height,
            "items": [{"col": c, "row": r, "children": desenhar([w])} for w, c, r in self._items],
        }
