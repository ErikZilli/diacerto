"""Rótulo.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.widget.base.telement import TElement


class TLabel(TElement):
    def __init__(
        self,
        value: str,
        color: str | None = None,
        fontsize: str | None = None,
        decoration: str | None = None,
    ) -> None:
        super().__init__("label")
        self._value, self._color, self._font_size, self._decoration = value, color, fontsize, decoration

    def get_value(self) -> str:
        return self._value

    def _props(self) -> dict[str, Any]:
        return {
            "value": self._value,
            "color": self._color,
            "font_size": self._font_size,
            "decoration": self._decoration,
        }
