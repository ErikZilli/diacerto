"""Botão que abre um painel com o conteúdo.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.widget.base.telement import TElement


class TExpander(TElement):
    def __init__(self, label: str = "") -> None:
        super().__init__("div")
        self._label = label
        self._caret_side: str | None = None
        self._pull_side: str | None = None
        self._button: dict[str, Any] = {}

    def set_caret_side(self, caret_side: str) -> None:
        """`left` ou `right`."""
        self._caret_side = caret_side

    def set_pull_side(self, side: str) -> None:
        self._pull_side = side

    def set_button_property(self, property: str, value: Any) -> None:
        """`class` e `icon`."""
        self._button[property] = value

    def _props(self) -> dict[str, Any]:
        return {
            "label": self._label,
            "icon": self._button.get("icon"),
            "class": self._button.get("class"),
            "caret_side": self._caret_side,
            "pull_side": self._pull_side,
        }
