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
        fontsize: Any = None,
        decoration: str | None = None,
        size: Any = None,
    ) -> None:
        super().__init__("label")
        self._value, self._color, self._font_size, self._decoration = value, color, fontsize, decoration
        self._size = size
        self._align: str | None = None
        self._toggle_visibility = False

    def set_value(self, value: str) -> None:
        self._value = value

    def get_value(self) -> str:
        return self._value

    def add(self, *children: Any) -> None:
        """Texto soma no rótulo. Componente vira filho."""
        for filho in children:
            if isinstance(filho, str):
                self._value += filho
            else:
                super().add(filho)

    def set_size(self, width: Any, height: Any = None) -> None:
        self._size = width

    def get_size(self) -> Any:
        return self._size

    def set_font_color(self, color: str) -> None:
        self._color = color

    def set_font_size(self, size: Any) -> None:
        self._font_size = size

    def set_font_style(self, decoration: str) -> None:
        """Letras `b` (negrito), `i` (itálico) e `u` (sublinhado), juntas ou não."""
        self._decoration = decoration

    def set_text_align(self, align: str) -> None:
        self._align = align

    def enable_toggle_visibility(self, toggle_visibility: bool = True) -> None:
        """O valor aparece embaçado, com um botão para mostrar."""
        self._toggle_visibility = toggle_visibility

    def _props(self) -> dict[str, Any]:
        return {
            "value": self._value,
            "color": self._color,
            "font_size": self._font_size,
            "decoration": self._decoration,
            "for": self.get_property("for"),
            "align": self._align,
            "width": self._size,
            "toggle_visibility": self._toggle_visibility or None,
        }
