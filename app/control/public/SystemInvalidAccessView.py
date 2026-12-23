"""Aviso: o acesso por código não vale mais.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.public.aviso import aviso_de_acesso
from app.lib.util.ApplicationTranslator import _t
from nucleo.control import TPage


class SystemInvalidAccessView(TPage):
    """Sem a mensagem de `message64` da origem: um link mostraria qualquer texto com a cara do sistema."""

    LAYOUT = "blank"

    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title(_t("Invalid access"))
        self.add(
            aviso_de_acesso(
                _t("Invalid access"), _t("The access code is invalid or has expired. Log in again")
            )
        )
