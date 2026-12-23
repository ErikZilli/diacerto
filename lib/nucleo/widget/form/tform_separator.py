"""Título com uma linha embaixo, entre partes do formulário.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.widget.base.telement import TElement


class TFormSeparator(TElement):
    def __init__(
        self, text: str, font_color: str | None = None, font_size: Any = 16, separator_color: str = "#eeeeee"
    ) -> None:
        super().__init__("div")
        self._text, self._font_color, self._font_size = text, font_color, font_size
        self._separator_color = separator_color

    def set_font_size(self, size: Any) -> None:
        self._font_size = size

    def set_font_color(self, color: str) -> None:
        self._font_color = color

    def set_separator_color(self, color: str) -> None:
        self._separator_color = color

    def _props(self) -> dict[str, Any]:
        return {
            "text": self._text,
            "font_color": self._font_color,
            "font_size": self._font_size,
            "separator_color": self._separator_color,
        }
