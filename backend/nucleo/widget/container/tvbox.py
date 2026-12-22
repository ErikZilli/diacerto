"""Componentes um embaixo do outro.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any, Self

from nucleo.widget.base.telement import TElement


class TVBox(TElement):
    def __init__(self) -> None:
        super().__init__("div")

    def add_col_set(self, *children: Any) -> None:
        self.add(*children)

    @classmethod
    def pack(cls, *children: Any) -> Self:
        caixa = cls()
        caixa.add(*children)
        return caixa
