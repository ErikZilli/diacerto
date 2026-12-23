"""Código de barras. Vai o valor, e o cliente desenha.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError
from nucleo.widget.util.tqr_code_display import TQRCodeDisplay

_TIPOS = ("ean13", "code128", "code39", "inter25", "codabar", "upca", "pharma")


class TBarcodeDisplay(TQRCodeDisplay):
    def __init__(self, value: Any) -> None:
        super().__init__(value)
        self._height = 100
        self._type = "code128"

    def set_type(self, type: str) -> None:
        if type not in _TIPOS:
            raise NucleoError(f"{AdiantiCoreTranslator.translate('Unsupported type')}: {type}")
        self._type = type

    def _props(self) -> dict[str, Any]:
        return {**super()._props(), "barcode_type": self._type}
