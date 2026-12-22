"""Vários textos livres no mesmo campo.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.widget.form.tselect import TSelect


class TMultiEntry(TSelect):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._max_size = 0

    def set_max_size(self, maxsize: int) -> None:
        self._max_size = maxsize

    def _props(self) -> dict[str, Any]:
        return {**super()._props(), "items": None, "max_size": self._max_size or None}
