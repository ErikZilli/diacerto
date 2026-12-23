"""O caminho entre a senha certa e a primeira página: 2FA, termos, senha vencida e unidade.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemUser import SystemUser
from app.model.apoio import transacao, usuario_da_sessao
from app.service.auth.ApplicationAuthenticationService import ApplicationAuthenticationService, LoginStep
from nucleo.control import TAction, TWindow
from nucleo.core import AdiantiCoreLoader
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.permissao import classe_de_login, pode_abrir_por_link
from nucleo.registry import TSession
from nucleo.validator import TRequiredValidator
from nucleo.widget.dialog import TInputDialog
from nucleo.widget.form import TCombo, TEntry, THtmlEditor, TLabel
from nucleo.wrapper import BootstrapFormBuilder

VAZIA = "EmptyPage"
ANTERIOR = ("previous_class", "previous_method", "previous_parameters")


def seguir(passo: LoginStep, param: Mapping[str, Any]) -> None:
    """Abre a janela da etapa que falta ou, se não falta nada, a página da pessoa."""
    origem = {nome: param[nome] for nome in ANTERIOR if param.get(nome)}
    if passo is LoginStep.TWO_FACTOR:
        _pedir_codigo(origem)
    elif passo is LoginStep.TERMS:
        _pedir_aceite(origem)
    elif passo is LoginStep.RENEW_PASSWORD:
        AdiantiCoreApplication.goto_page("SystemPasswordRenewalForm")
    elif passo is LoginStep.UNIT:
        _pedir_unidade(origem)
    else:
        _abrir_a_primeira(origem)


def pagina_inicial() -> str:
    """A página inicial da pessoa, se ela ainda puder abrir."""
    with transacao("permission"):
        programa = SystemUser(usuario_da_sessao()).frontpage
    classe = str(programa.controller) if programa else VAZIA
    return classe if AdiantiCoreApplication.pode_executar(classe) else VAZIA


def _abrir_a_primeira(origem: Mapping[str, Any]) -> None:
    TSession.set_value("frontpage", pagina_inicial())
    classe, metodo = str(origem.get("previous_class") or ""), str(origem.get("previous_method") or "")
    # veio do navegador e pode ter sido montado por outra pessoa: vale o mesmo que um link
    if classe and classe != classe_de_login() and AdiantiCoreApplication.pode_executar(classe, metodo):
        alvo = AdiantiCoreLoader.autoload(classe)
        if alvo is not None and pode_abrir_por_link(alvo, metodo):
            AdiantiCoreApplication.goto_page(classe, metodo or None, _parametros(origem))
            return
    AdiantiCoreApplication.goto_page(TSession.get_value("frontpage"))


def _parametros(origem: Mapping[str, Any]) -> dict[str, Any]:
    try:
        dados = json.loads(str(origem.get("previous_parameters") or "{}"))
    except ValueError:
        return {}
    return {k: v for k, v in dados.items() if k not in ("class", "method")} if isinstance(dados, dict) else {}


def _perguntar(titulo: str, form: BootstrapFormBuilder, rotulo: str, metodo: str, origem: Any) -> None:
    # a janela fica aberta se o servidor recusar; quem aceita fecha com fechar_etapa
    acao = TAction([classe_de_login(), metodo], {**origem, "static": "1", "stay-open": "1"})
    form.add_action(rotulo, acao, "fas:check").add_style_class("btn-primary")
    TInputDialog(titulo, form)


def fechar_etapa() -> None:
    TWindow.close_window("TInputDialog")


def _pedir_codigo(origem: Mapping[str, Any]) -> None:
    codigo = TEntry("two_factor")  # este nome fica fora dos logs
    codigo.set_mask("999999")
    codigo.disable_auto_complete()
    codigo.set_size("100%")
    form = BootstrapFormBuilder("two_factor_form")
    form.add_content([TLabel(_t("Enter the 6-digit code from your authenticator app"))])
    form.add_fields([TLabel(_t("Authentication code"))], [codigo])
    _perguntar(_t("Two factor authentication"), form, _t("Authenticate"), "on_confirm_code", origem)


def _pedir_aceite(origem: Mapping[str, Any]) -> None:
    termos = THtmlEditor("term_policy")
    termos.disable_toolbar()
    termos.set_editable(False)
    termos.set_size("100%", 260)
    termos.set_value(ApplicationAuthenticationService.get_terms())
    form = BootstrapFormBuilder("term_policy_form")
    form.add_fields([termos])
    form.add_content([TLabel(_t("By accepting, you confirm that you have read and agree to the terms"))])
    _perguntar(
        _t("Terms of use and privacy policy"), form, _t("I have read and agree"), "on_accept_terms", origem
    )


def _pedir_unidade(origem: Mapping[str, Any]) -> None:
    unidade = TCombo("unit_id")
    unidade.add_items(ApplicationAuthenticationService.get_unit_options())
    unidade.set_size("100%")
    unidade.add_validation(_t("Unit"), TRequiredValidator())
    form = BootstrapFormBuilder("unit_form")
    form.add_fields([TLabel(_t("Unit"))], [unidade])
    _perguntar(_t("Choose the unit"), form, _t("Log in"), "on_choose_unit", origem)
