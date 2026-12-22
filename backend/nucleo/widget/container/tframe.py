"""Moldura com legenda.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.widget.base.telement import TElement


class TFrame(TElement):
    def __init__(self, width: Any = None, height: Any = None) -> None:
        super().__init__("fieldset")
        self._width, self._height = width, height
        self._legend: str | None = None

    def set_legend(self, legend: str) -> None:
        self._legend = legend

    def get_legend(self) -> str | None:
        return self._legend

    def get_id(self) -> Any:
        return self.get_property("id")

    def get_size(self) -> tuple[Any, Any]:
        return self._width, self._height

    def _props(self) -> dict[str, Any]:
        return {"legend": self._legend, "width": self._width, "height": self._height}
