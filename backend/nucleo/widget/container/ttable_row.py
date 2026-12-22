"""Linha de TTable.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError
from nucleo.widget.base.telement import TElement
from nucleo.widget.container.thbox import THBox
from nucleo.widget.container.ttable_cell import TTableCell


class TTableRow(TElement):
    def __init__(self, section: str = "tbody") -> None:
        super().__init__("tr")
        self._section = section

    def add_cell(self, value: Any) -> TTableCell:
        if value is None:
            mensagem = "Method ^1 does not accept null values"
            raise NucleoError(AdiantiCoreTranslator.translate(mensagem, "TTableRow.add_cell"))
        celula = TTableCell(value, "th" if self._section == "thead" else "td")
        self.add(celula)
        return celula

    def add_multi_cell(self, *values: Any) -> TTableCell:
        """Vários componentes na mesma célula."""
        return self.add_cell(THBox.pack(*values))

    def _props(self) -> dict[str, Any]:
        return {"section": self._section, "class": self.get_property("class")}
