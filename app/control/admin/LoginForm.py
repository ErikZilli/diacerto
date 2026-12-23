"""Tela de entrada.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import json
from typing import Any

from app.lib.control.admin.entrada import com_fundo, por_logo
from app.lib.control.admin.etapas import ANTERIOR, fechar_etapa, seguir
from app.lib.util.ApplicationTranslator import _t
from app.service.auth.ApplicationAuthenticationService import ApplicationAuthenticationService, LoginStep
from app.service.system.SystemPermissionService import SystemPermissionService
from nucleo.control import TAction, TPage
from nucleo.core import AdiantiApplicationConfig, AdiantiCoreTranslator
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.excecoes import NaoAutenticadoError, ValidacaoError
from nucleo.core.permissao import abre_por_link
from nucleo.registry import TSession
from nucleo.validator import TRequiredValidator
from nucleo.widget.base import TScript
from nucleo.widget.form import TCombo, TEntry, THidden, TModalForm, TPassword

FORM = "form_login"


class LoginForm(TPage):
    """As unidades aparecem ao sair da senha, se ela conferir. A origem mostra as de qualquer login."""

    LAYOUT = "blank"

    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        param = param or {}
        config = AdiantiApplicationConfig.get()
        geral, permissao = config.get("general", {}), config.get("permission", {})
        self.set_page_title(_t("Log in"))

        login, senha = TEntry("login"), TPassword("password")
        for campo in (login, senha):
            campo.set_size("100%")
        login.set_property("autofocus", "autofocus")
        login.add_validation(_t("Login name"), TRequiredValidator())
        senha.add_validation(_t("Password"), TRequiredValidator())
        senha.disable_toggle_visibility()

        self.form = TModalForm(FORM)
        titulo = str(geral.get("title") or _t("Log in"))
        self.form.set_form_title(titulo)
        por_logo(self.form, titulo)
        self.form.add_row_field(_t("Login name"), login, True)
        self.form.add_row_field(_t("Password"), senha, True)
        if str(geral.get("multiunit")) == "1":
            unidade = TCombo("unit_id")
            unidade.set_size("100%")
            senha.set_exit_action(TAction([self, "on_exit_password"], {"static": "1"}))
            self.form.add_row_field(_t("Unit"), unidade, True)
        if str(geral.get("multi_lang")) == "1" and geral.get("lang_options"):
            idioma = TCombo("lang_id")
            idioma.add_items(geral["lang_options"])
            idioma.set_default_option(False)
            idioma.set_value(AdiantiCoreTranslator.get_language())
            idioma.set_size("100%")
            self.form.add_row_field(_t("Language"), idioma, True)
        for nome, valor in _pagina_pedida(param).items():
            escondido = THidden(nome)
            escondido.set_value(valor)
            self.form.add_field(escondido)
            self.form.add_row_content(escondido)

        self.form.add_action(_t("Log in"), TAction([self, "on_login"], {"static": "1"}), "")
        if str(permissao.get("user_register")) == "1":
            self.form.add_footer_action_link(
                _t("Create account"), TAction(["SystemRegistrationForm", "on_load"]), ""
            )
        if str(permissao.get("reset_password")) == "1":
            self.form.add_footer_action_link(
                _t("Reset password"), TAction(["SystemRequestPasswordResetForm", "on_load"]), ""
            )
        self.add(com_fundo(self.form))

    @abre_por_link
    def on_load(self, param: Any = None) -> None:
        """Só abre a tela."""

    def on_login(self, param: Any = None) -> None:
        self.form.validate()
        dados = self.form.get_data()
        # um passo pendente de outra tentativa não pode valer para esta
        passo = ApplicationAuthenticationService.login(
            dados.login, dados.password, param.get("unit_id"), param.get("lang_id")
        )
        if passo is LoginStep.UNIT:
            # Enter na senha não sai do campo: a lista chega agora e a pessoa confirma
            _mostrar_unidades(ApplicationAuthenticationService.get_unit_options())
            falta = _t("Choose the unit")
            AdiantiCoreApplication.mostrar_erro(ValidacaoError(falta, FORM, {"unit_id": [falta]}))
            return
        seguir(passo, param)

    @staticmethod
    def on_exit_password(param: Any = None) -> None:
        """Preenche as unidades. Senha errada não diz nada: quem responde é o botão de entrar."""
        param = param or {}
        login, senha = str(param.get("login") or ""), str(param.get("password") or "")
        _mostrar_unidades(ApplicationAuthenticationService.get_units(login, senha))

    @classmethod
    def on_confirm_code(cls, param: Any) -> None:
        cls._etapa(ApplicationAuthenticationService.confirm_code(str(param.get("two_factor") or "")), param)

    @classmethod
    def on_accept_terms(cls, param: Any) -> None:
        cls._etapa(ApplicationAuthenticationService.accept_terms(), param)

    @staticmethod
    def _etapa(passo: LoginStep, param: Any) -> None:
        fechar_etapa()
        seguir(passo, param)

    @staticmethod
    def reload_permissions(param: Any = None) -> None:
        if not TSession.get_value("logged"):
            raise NaoAutenticadoError(_t("Your session has expired"))
        SystemPermissionService.reload_permissions()
        TScript.create("reload_shell")

    @staticmethod
    def on_end_impersonation(param: Any = None) -> None:
        """Quem abriu a conta de outra pessoa volta para a dela."""
        ApplicationAuthenticationService.end_impersonation()
        TScript.create("reload_shell")
        AdiantiCoreApplication.goto_page("EmptyPage")

    @staticmethod
    def on_logout(param: Any = None) -> None:
        ApplicationAuthenticationService.logout()
        AdiantiCoreApplication.goto_page("LoginForm")


def _mostrar_unidades(unidades: dict[int, str]) -> None:
    if str(AdiantiApplicationConfig.get().get("general", {}).get("multiunit")) == "1":
        TCombo.reload(FORM, "unit_id", unidades)  # a primeira já vem marcada


def _pagina_pedida(param: dict[str, Any]) -> dict[str, str]:
    """De onde a pessoa veio, para voltar depois de entrar. O engine manda quando a sessão acabou."""
    if not param.get("previous_class") or param["previous_class"] == "LoginForm":
        return {}
    if param.get("previous_parameters"):
        outros = str(param["previous_parameters"])
    else:
        fora = ("class", "method", "static", "login", "password", "unit_id", "lang_id", *ANTERIOR)
        outros = json.dumps({k: v for k, v in param.items() if k not in fora})
    return {
        "previous_class": str(param["previous_class"]),
        "previous_method": str(param.get("previous_method") or ""),
        "previous_parameters": outros,
    }
