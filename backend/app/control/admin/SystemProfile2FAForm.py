"""Liga e desliga a verificação em duas etapas da própria pessoa.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemUser import SystemUser
from app.model.apoio import usuario_da_sessao
from app.service.auth.SystemTwoFactorService import SystemTwoFactorService
from nucleo.control import TAction, TPage
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.permissao import abre_por_link
from nucleo.database import TTransaction
from nucleo.validator import TRequiredValidator
from nucleo.widget.dialog import TAlert, TToast
from nucleo.widget.form import TEntry, TLabel, TPassword
from nucleo.widget.util import TQRCodeDisplay
from nucleo.wrapper import BootstrapFormBuilder


class SystemProfile2FAForm(TPage):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title(_t("Two factor authentication"))
        self.set_target_container("adianti_right_panel")
        self.form = BootstrapFormBuilder("form_profile_2fa")
        self._codigo = TEntry("code")
        self._codigo.set_max_length(6)
        self._codigo.set_size(140)
        self._codigo.set_property("inputmode", "numeric")
        self._codigo.set_property("autocomplete", "one-time-code")
        self._senha = TPassword("current_password")
        self._senha.set_size("100%")

    def _pedir(self, texto: str, rotulo: str, campo: Any, metodo: str, botao: str) -> None:
        self.form.add_content([TAlert("info", texto, False)])
        campo.add_validation(rotulo, TRequiredValidator())
        self.form.add_fields([TLabel(rotulo)], [campo])
        self.form.add_action(botao, TAction([self, metodo]), "fas:check").add_style_class("btn-primary")
        self.add(self.form)

    @abre_por_link
    def on_load(self, param: Any = None) -> None:
        with TTransaction.open("permission"):
            ligado = bool(SystemUser(usuario_da_sessao()).otp_secret)
        if ligado:
            texto = _t("It is on. To turn it off, type the code shown in the application")
            self._pedir(texto, _t("Authentication code"), self._codigo, "on_disable", _t("Turn off"))
        else:
            texto = _t(
                "Besides the password, the login will ask for a code from an application on your phone"
            )
            self._pedir(texto, _t("Current password"), self._senha, "on_begin", _t("Continue"))

    def on_begin(self, param: Any = None) -> None:
        """Mostra o QR code. Só vale depois do primeiro código certo."""
        novo = SystemTwoFactorService.begin(str((param or {}).get("current_password") or ""))
        imagem = TQRCodeDisplay(novo["uri"])
        imagem.set_height(220)
        imagem.set_property("alt", _t("QR code to read with the application"))
        self.form.add_content([imagem])
        self.form.add_fields([TLabel(_t("Or type this key"))], [TLabel(novo["secret"])])
        texto = _t("Read the code with the authentication application and type the number that it shows")
        self._pedir(texto, _t("Authentication code"), self._codigo, "on_enable", _t("Turn on"))

    def on_enable(self, param: Any = None) -> None:
        SystemTwoFactorService.enable(str((param or {}).get("code") or ""))
        self._pronto(_t("Two factor authentication is on"))

    def on_disable(self, param: Any = None) -> None:
        SystemTwoFactorService.disable(str((param or {}).get("code") or ""))
        self._pronto(_t("Two factor authentication is off"))

    def _pronto(self, texto: str) -> None:
        TToast.show("success", texto)
        AdiantiCoreApplication.load_page("SystemProfileView", "on_load")
