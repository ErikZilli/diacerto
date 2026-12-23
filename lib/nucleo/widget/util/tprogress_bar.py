"""Barra de progresso.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.widget.base.telement import TElement
from nucleo.widget.util.comum import simples


class TProgressBar(TElement):
    def __init__(self) -> None:
        super().__init__("div")
        self._value: Any = 0
        self._mask: str | None = None
        self._class = "info"
        self._label: str | None = None

    def set_mask(self, mask: str) -> None:
        """Texto da barra, com `{value}`. Padrão: `{value}%`."""
        self._mask = mask

    def set_class(self, class_name: str) -> None:
        """`info`, `success`, `warning` ou `danger`."""
        self._class = class_name

    def set_value(self, value: Any) -> None:
        self._value = value

    def set_label(self, label: str) -> None:
        """O que a barra mede, para leitor de tela."""
        self._label = label

    def _props(self) -> dict[str, Any]:
        return {"value": simples(self._value), "mask": self._mask, "class": self._class, "label": self._label}
