"""Pedido do link para criar outra senha.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.control.public.aviso import aviso_de_acesso
from app.lib.util.ApplicationTranslator import _t
from app.service.auth.SystemPasswordService import SystemPasswordService
from nucleo.control import TAction, TPage
from nucleo.core import AdiantiApplicationConfig
from nucleo.core.excecoes import NucleoError
from nucleo.core.permissao import abre_por_link
from nucleo.validator import TRequiredValidator
from nucleo.widget.dialog import TMessage
from nucleo.widget.form import TEntry, TModalForm


class SystemRequestPasswordResetForm(TPage):
    LAYOUT = "blank"

    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title(_t("Reset password"))
        if not _ligado():
            self.add(aviso_de_acesso(_t("Reset password"), _t("The password reset is disabled")))
            return
        login = TEntry("login")
        login.set_size("100%")
        login.add_validation(_t("Login name"), TRequiredValidator())
        self.form = TModalForm("form_password_reset")
        self.form.set_form_title(_t("Reset password"))
        self.form.add_row_field(_t("Login name"), login, True)
        self.form.add_action(_t("Send"), TAction([self, "on_request"], {"static": "1"}), "")
        self.form.add_footer_action_link(_t("Back"), TAction(["LoginForm", "on_load"]), "")
        self.add(self.form)

    @abre_por_link
    def on_load(self, param: Any = None) -> None:
        """Só abre a tela."""

    def on_request(self, param: Any = None) -> None:
        if not _ligado():
            raise NucleoError(_t("The password reset is disabled"))
        self.form.validate()
        texto = SystemPasswordService.request_reset(str(self.form.get_data().login))
        TMessage("info", texto, TAction(["LoginForm", "on_load"]))


def _ligado() -> bool:
    return str(AdiantiApplicationConfig.get().get("permission", {}).get("reset_password")) == "1"
