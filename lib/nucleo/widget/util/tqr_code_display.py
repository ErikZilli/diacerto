"""QR Code. Vai o valor, e o cliente desenha.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.util.std_class import to_text
from nucleo.widget.base.telement import TElement


class TQRCodeDisplay(TElement):
    def __init__(self, value: Any) -> None:
        super().__init__("img")
        self._value = value
        self._height = 400

    def set_value(self, value: Any) -> None:
        self._value = value

    def set_height(self, height: int) -> None:
        self._height = height

    def get_value(self) -> Any:
        return self._value

    def _props(self) -> dict[str, Any]:
        return {"value": to_text(self._value), "height": self._height}
