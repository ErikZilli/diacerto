"""Corpo de e-mail com visual, a partir de um modelo de app/resources.

O modelo é só o miolo: a moldura, igual para todos, está em `email.html`. Programa de e-mail só entende
estilo escrito em cada marca, que o THtmlRenderer tira, por isso a troca é feita aqui. O valor entra sempre
escapado: nome digitado por pessoa não vira link nem marcação no e-mail de ninguém.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import re
from html import escape
from pathlib import Path
from typing import Any

from app.lib.util.ApplicationTranslator import ApplicationTranslator
from nucleo.core import AdiantiApplicationConfig

_RECURSOS = Path(__file__).resolve().parents[2] / "resources"
_VARIAVEL = re.compile(r"\{\{(\w+)\}\}")


class EmailTemplate:
    @staticmethod
    def render(path: str, subject: str, replaces: dict[str, Any]) -> str:
        """`path` é de app/resources, como `system/admin/reset_password.html`."""
        geral = AdiantiApplicationConfig.get().get("general", {})
        valores = {
            "lang": ApplicationTranslator.get_language(),
            "app_title": geral.get("title") or geral.get("application") or "",
            **replaces,
            "subject": subject,
        }
        moldura = (_RECURSOS / "email.html").read_text("utf-8")
        modelo = moldura.replace("<!--[content]-->", (_RECURSOS / path).read_text("utf-8"))
        modelo = ApplicationTranslator.translate_template(modelo)
        # uma passada só: `{{link}}` dentro de um nome continua sendo texto
        return _VARIAVEL.sub(lambda m: escape(str(valores.get(m[1]) or "")), modelo)
