"""Cartão com um aviso e o caminho para entrar de novo.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from app.lib.util.ApplicationTranslator import _t
from nucleo.control import TAction
from nucleo.widget.form import TLabel, TModalForm


def aviso_de_acesso(titulo: str, texto: str) -> TModalForm:
    cartao = TModalForm("form_access_notice")
    cartao.set_form_title(titulo)
    cartao.add_row_content(TLabel(texto))
    cartao.add_footer_action_link(_t("Log in"), TAction(["LoginForm", "on_load"]), "")
    return cartao
