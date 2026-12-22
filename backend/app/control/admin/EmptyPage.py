"""Página vazia, para quem não tem página inicial.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.util.ApplicationTranslator import _t
from nucleo.control import TPage


class EmptyPage(TPage):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title(_t("Start"))
