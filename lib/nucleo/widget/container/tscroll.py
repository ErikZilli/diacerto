"""Área com barra de rolagem.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.widget.base.telement import TElement


class TScroll(TElement):
    def __init__(self) -> None:
        super().__init__("div")
        self._width: Any = None
        self._height: Any = None
        self._margin = 2
        self._transparent = False

    def set_size(self, width: Any, height: Any) -> None:
        self._width, self._height = width, height

    def set_margin(self, margin: int) -> None:
        self._margin = margin

    def set_transparency(self, bool: bool) -> None:
        self._transparent = bool

    def _props(self) -> dict[str, Any]:
        return {
            "width": self._width,
            "height": self._height,
            "margin": self._margin,
            "transparent": self._transparent or None,
        }
