"""Cadastro feito pela própria pessoa, se `permission.user_register` deixar.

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
from app.model.admin.SystemGroup import SystemGroup
from app.model.admin.SystemUnit import SystemUnit
from app.model.admin.SystemUser import SystemUser
from app.service.auth.SystemLoginAttemptService import SystemLoginAttemptService
from app.service.auth.SystemPasswordService import SystemPasswordService
from app.service.system.SystemHookService import SystemHookService
from nucleo.control import TAction, TPage
from nucleo.core import AdiantiApplicationConfig
from nucleo.core.excecoes import NucleoError
from nucleo.core.permissao import abre_por_link
from nucleo.database import TTransaction
from nucleo.validator import TEmailValidator, TMaxLengthValidator, TRequiredValidator
from nucleo.widget.dialog import TMessage
from nucleo.widget.form import TEntry, TModalForm


class SystemRegistrationForm(TPage):
    LAYOUT = "blank"

    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title(_t("User registration"))
        if not _ligado():
            self.add(aviso_de_acesso(_t("User registration"), _t("The user registration is disabled")))
            return
        self.form = TModalForm("form_registration")
        self.form.set_form_title(_t("User registration"))
        for nome, rotulo in (("login", _t("Login name")), ("name", _t("Name")), ("email", _t("Email"))):
            campo = TEntry(nome)
            campo.set_size("100%")
            campo.add_validation(rotulo, TRequiredValidator())
            campo.add_validation(rotulo, TMaxLengthValidator(), [200])
            if nome == "email":
                campo.add_validation(rotulo, TEmailValidator())
            self.form.add_row_field(rotulo, campo, True)
        pedir_senha_nova(self.form, "password", "repassword")
        self.form.add_action(_t("Save"), TAction([self, "on_save"], {"static": "1"}), "")
        self.form.add_footer_action_link(_t("Back"), TAction(["LoginForm", "on_load"]), "")
        self.add(com_fundo(self.form))

    @abre_por_link
    def on_load(self, param: Any = None) -> None:
        """Só abre a tela."""

    def on_save(self, param: Any = None) -> None:
        permissao = AdiantiApplicationConfig.get().get("permission", {})
        if not _ligado():
            raise NucleoError(_t("The user registration is disabled"))
        self.form.validate()
        dados = self.form.get_data()
        login, email = str(dados.login).strip(), str(dados.email).strip()
        # responde se um login existe: sem limite, daria para descobrir todos
        SystemLoginAttemptService.register("cadastro", login)
        SystemPasswordService.check_new(dados.password, dados.repassword)
        with TTransaction.open("permission"):
            if SystemUser.new_from_login(login, False):
                raise NucleoError(_t("An user with this login is already registered"))
            if SystemUser.new_from_email(email, False):
                raise NucleoError(_t("An user with this e-mail is already registered"))
            # campo a campo: a origem grava tudo o que o navegador mandar
            usuario = SystemUser.create(
                {
                    "login": login,
                    "name": dados.name,
                    "email": email,
                    "active": "Y",
                    "frontpage_id": permissao.get("default_screen") or None,
                }
            )
            SystemPasswordService.set_password(usuario, dados.password)
            for id in _ids(permissao.get("default_groups")):
                if grupo := SystemGroup.find(id):
                    usuario.add_system_user_group(grupo)
            for id in _ids(permissao.get("default_units")):
                if unidade := SystemUnit.find(id):
                    usuario.add_system_user_unit(unidade)
            SystemHookService.on_after_user_creation(usuario)
        TMessage("info", _t("Account created"), TAction(["LoginForm", "on_load"]))


def _ids(texto: Any) -> list[int]:
    return [int(parte) for parte in str(texto or "").split(",") if parte.strip()]


def _ligado() -> bool:
    return str(AdiantiApplicationConfig.get().get("permission", {}).get("user_register")) == "1"
