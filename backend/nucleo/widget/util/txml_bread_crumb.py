"""Caminho da página lido do XML do menu.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError
from nucleo.widget.util.tbread_crumb import TBreadCrumb


class TXMLBreadCrumb(TBreadCrumb):
    def __init__(self, xml_file: str | Path, controller: str) -> None:
        super().__init__()
        from nucleo.widget.menu import TMenuParser  # type: ignore[import-not-found,unused-ignore]

        self._parser: Any = TMenuParser(xml_file)
        caminho = [parte for parte in self.get_path(controller) or () if parte]
        if not caminho:
            raise NucleoError(
                AdiantiCoreTranslator.translate("Class ^1 not found in ^2", controller, xml_file)
            )
        for parte in caminho:
            self.add_item(parte)

    def get_path(self, controller: str) -> list[str] | None:
        return self._parser.get_path(controller)
