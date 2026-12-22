"""Hora.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from nucleo.widget.form.tdate import TDate


class TTime(TDate):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._mask = self._database_mask = "hh:ii"

    def set_mask(self, mask: str) -> None:
        self._mask = self._database_mask = mask
