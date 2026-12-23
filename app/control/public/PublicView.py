"""Página aberta sem entrar. Só abre se estiver em `permission.public_classes`.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.util.ApplicationTranslator import _t
from nucleo.control import TPage
from nucleo.widget.base import TElement
from nucleo.widget.container import TPanelGroup


class PublicView(TPage):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title(_t("Public page"))
        painel = TPanelGroup(_t("Public page"))
        painel.add(TElement.tag("p", _t("This page opens without a login")))
        self.add(painel)
