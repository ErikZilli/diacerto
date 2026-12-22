"""Célula de TTable. `set_property`: colspan, rowspan, align, valign, width e class.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.widget.base.telement import TElement


class TTableCell(TElement):
    def __init__(self, value: Any, tag: str = "td") -> None:
        super().__init__(tag)
        self.add(value)

    def _props(self) -> dict[str, Any]:
        nomes = ("colspan", "rowspan", "align", "valign", "width", "class")
        return {"tag": self._tag, **{nome: self.get_property(nome) for nome in nomes}}
