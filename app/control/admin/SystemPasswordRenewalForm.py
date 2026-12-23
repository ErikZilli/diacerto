"""Troca da senha vencida, ou da senha padrão, no meio da entrada.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.admin.entrada import com_fundo
from app.lib.control.admin.etapas import seguir
from app.lib.control.admin.senha_nova import pedir_senha_nova
from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemUserOldPassword import SystemUserOldPassword
from app.service.auth.ApplicationAuthenticationService import ApplicationAuthenticationService
from nucleo.control import TAction, TPage
from nucleo.widget.dialog import TToast
from nucleo.widget.form import TLabel, TModalForm


class SystemPasswordRenewalForm(TPage):
    LAYOUT = "blank"

    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title(_t("Password renewal"))
        self.form = TModalForm("form_password_renewal")
        self.form.set_form_title(_t("Password renewal"))
        if ApplicationAuthenticationService.pending_default_password():
            motivo = _t("You are using the default password. Create your own to continue")
        else:
            dias = SystemUserOldPassword.get_days()
            motivo = _t("Your password is more than ^1 days old. Create a new one", dias)
        self.form.add_row_content(TLabel(motivo))
        pedir_senha_nova(self.form)
        self.form.add_action(_t("Save"), TAction([self, "on_renewal"], {"static": "1"}), "")
        self.add(com_fundo(self.form))

    def on_renewal(self, param: Any = None) -> None:
        """Só funciona depois da senha antiga. A origem pede para entrar de novo; aqui a entrada continua."""
        self.form.validate()
        dados = self.form.get_data()
        passo = ApplicationAuthenticationService.renew_password(dados.password1, dados.password2)
        TToast.show("success", _t("The password has been changed"))
        seguir(passo, {})
