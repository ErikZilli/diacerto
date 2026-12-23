"""Boas-vindas: a primeira página de quem entra.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.lib.util.ApplicationTranslator import _t
from nucleo.control import TPage
from nucleo.core import AdiantiApplicationConfig
from nucleo.registry import TSession
from nucleo.widget.template import THtmlRenderer

_MODELO = Path(__file__).resolve().parents[1] / "resources" / "jumbotron.html"


class WelcomeView(TPage):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title(_t("Welcome"))
        texto = AdiantiApplicationConfig.get().get("general", {}).get("welcome_message") or ""
        titulo = f"{_t('Welcome')}, {TSession.get_value('username')}"
        self.add(THtmlRenderer.create(_MODELO, {"title": titulo, "content": str(texto)}))
