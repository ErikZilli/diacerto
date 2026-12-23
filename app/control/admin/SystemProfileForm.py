"""A própria pessoa muda os dados dela e a senha.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.lib.control.admin.cadastro import texto
from app.lib.control.admin.usuarios import EXTRAS, com_extras
from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemUser import SystemUser
from app.model.apoio import usuario_da_sessao
from app.service.auth.ApplicationAuthenticationService import ApplicationAuthenticationService
from app.service.auth.SystemEmailService import SystemEmailService
from app.service.auth.SystemPasswordService import SystemPasswordService
from app.service.system.SystemPhotoService import EXTENSOES, MAXIMO_MB, SystemPhotoService
from nucleo.control import TAction, TPage
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.arquivos import consumir_envio
from nucleo.database import TTransaction
from nucleo.registry import TSession
from nucleo.validator import TEmailValidator
from nucleo.widget.base import TScript
from nucleo.widget.dialog import TAlert, TToast
from nucleo.widget.form import TFile, TFormSeparator, TLabel, TPassword
from nucleo.wrapper import BootstrapFormBuilder


class SystemProfileForm(TPage):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title(_t("Profile"))
        self.set_target_container("adianti_right_panel")
        self.form = BootstrapFormBuilder("SystemProfileForm")
        login, email = texto("login"), texto("email", _t("Email"))
        login.set_editable(False)
        email.add_validation(_t("Email"), TEmailValidator())
        self.form.add_fields([TLabel(_t("Name"))], [texto("name", _t("Name"), True)])
        self.form.add_fields([TLabel(_t("Login name"))], [login])
        self.form.add_fields([TLabel(_t("Email"))], [email])
        for nome, rotulo in EXTRAS if com_extras() else ():
            self.form.add_fields([TLabel(_t(rotulo))], [texto(nome, _t(rotulo))])
        foto = TFile("photo")
        foto.set_allowed_extensions(EXTENSOES)
        foto.set_limit_upload_size(MAXIMO_MB)
        foto.set_tip(_t("JPG or PNG, up to ^1 MB. It is cropped to a square", MAXIMO_MB))
        self.form.add_fields([TLabel(_t("Photo"))], [foto])
        self.form.add_content([TFormSeparator(_t("Password"))])
        aviso = _t("Changing the e-mail or the password asks for the current password")
        self.form.add_content([TAlert("info", aviso, False)])
        for nome, rotulo in (
            ("current_password", _t("Current password")),
            ("password1", _t("New password")),
            ("password2", _t("Password confirmation")),
        ):
            senha = TPassword(nome)
            senha.disable_auto_complete()
            senha.set_size("100%")
            self.form.add_fields([TLabel(rotulo)], [senha])
        salvar = self.form.add_action(_t("Save"), TAction([self, "on_save"]), "fas:check")
        salvar.add_style_class("btn-primary")
        if SystemPhotoService.exists(usuario_da_sessao()):
            tirar = TAction([self, "on_remove_photo"], {"static": "1"})
            tirar.set_post()
            self.form.add_action_link(_t("Remove photo"), tirar, "far:trash-alt red")
        self.add(self.form)

    def on_edit(self, param: Any = None) -> None:
        with TTransaction.open("permission"):
            usuario = SystemUser(usuario_da_sessao())
        nomes = ("name", "login", "email", *(nome for nome, _ in EXTRAS))
        self.form.set_data({nome: usuario[nome] for nome in nomes})

    def on_save(self, param: Any = None) -> None:
        self.form.validate()
        dados = self.form.get_data()
        email = str(dados.email or "").strip() or None
        with TTransaction.open("permission"):
            muda_email = email != (SystemUser(usuario_da_sessao()).email or None)
        if dados.password1:
            SystemPasswordService.check_new(dados.password1, dados.password2)
        if muda_email or dados.password1:
            # é pelo e-mail que se recupera a senha: quem achou a tela aberta não pode trocar nenhum dos dois
            ApplicationAuthenticationService.confirm_password(dados.current_password)
        with TTransaction.open("permission"):
            # recusado aqui, o arquivo enviado ainda serve para a próxima tentativa
            SystemEmailService.check(SystemUser(usuario_da_sessao()), email)
        foto = _foto_enviada(dados.photo)  # recusada, nada é gravado. Fora da transação: reduzir demora
        with TTransaction.open("permission"):
            usuario = SystemUser(usuario_da_sessao())
            SystemEmailService.check(usuario, email)
            antigo = usuario.email
            usuario["name"], usuario.email = dados.name, email
            for nome, _ in EXTRAS if com_extras() else ():
                usuario[nome] = getattr(dados, nome) or None
            usuario.store()
            if muda_email:
                SystemEmailService.register_change(usuario, antigo)
        if foto is not None:
            SystemPhotoService.store(usuario.id, foto)
        if dados.password1:
            SystemPasswordService.change(dados.current_password, dados.password1, dados.password2)
        TSession.set_value("username", usuario["name"])
        TSession.set_value("usermail", usuario.email)
        TToast.show("success", _t("Record saved"))
        TScript.create("reload_shell")
        AdiantiCoreApplication.load_page("SystemProfileView", "on_load")

    def on_remove_photo(self, param: Any = None) -> None:
        SystemPhotoService.delete(usuario_da_sessao())
        TToast.show("success", _t("Photo removed"))
        TScript.create("reload_shell")
        AdiantiCoreApplication.load_page("SystemProfileView", "on_load")


def _foto_enviada(envio: Any) -> Any:
    """Já conferida e reduzida, ou None se a pessoa não mandou foto. O arquivo recebido não fica."""
    if not envio or not envio.get("upload_id"):
        return None
    caminho: Path = consumir_envio(envio["upload_id"], "photo")[0]
    try:
        return SystemPhotoService.open(caminho)
    finally:
        caminho.unlink(missing_ok=True)
