"""Senha nova pelo link recebido por e-mail.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.admin.entrada import com_fundo
from app.lib.control.admin.senha_nova import pedir_senha_nova
from app.lib.control.public.aviso import aviso_de_acesso
from app.lib.util.ApplicationTranslator import _t
from app.service.auth.SystemPasswordService import SystemPasswordService
from nucleo.control import TAction, TPage
from nucleo.core.permissao import abre_por_link
from nucleo.widget.dialog import TMessage
from nucleo.widget.form import THidden, TModalForm


class SystemPasswordResetForm(TPage):
    LAYOUT = "blank"

    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title(_t("Reset password"))
        if not SystemPasswordService.reset_enabled():
            self.add(aviso_de_acesso(_t("Reset password"), _t("The password reset is disabled")))
            return
        codigo = THidden("token")
        codigo.set_value(str((param or {}).get("token") or ""))
        self.form = TModalForm("form_new_password")
        self.form.set_form_title(_t("Reset password"))
        pedir_senha_nova(self.form)
        self.form.add_field(codigo)
        self.form.add_row_content(codigo)
        self.form.add_action(_t("Save"), TAction([self, "on_reset"], {"static": "1"}), "")
        self.add(com_fundo(self.form))

    @abre_por_link
    def on_load(self, param: Any = None) -> None:
        """Endereço do link do e-mail."""

    def on_reset(self, param: Any = None) -> None:
        SystemPasswordService.check_reset_enabled()
        self.form.validate()
        dados = self.form.get_data()
        SystemPasswordService.reset(str(dados.token or ""), dados.password1, dados.password2)
        TMessage("info", _t("The password has been changed"), TAction(["LoginForm", "on_load"]))
