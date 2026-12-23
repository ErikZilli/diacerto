"""Aviso: a conta entrou em outro lugar e esta sessão acabou.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.public.aviso import aviso_de_acesso
from app.lib.util.ApplicationTranslator import _t
from nucleo.control import TPage


class SystemConcurrentAccessView(TPage):
    LAYOUT = "blank"

    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title(_t("Session closed"))
        self.add(
            aviso_de_acesso(
                _t("Session closed"),
                _t("Your account was accessed in another session, so this one was closed. Log in again"),
            )
        )
