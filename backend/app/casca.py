"""O que fica em volta das páginas do template: menu, barra do topo, usuário e rodapé.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.control.admin.etapas import VAZIA
from app.control.admin.SystemSupportForm import SystemSupportForm
from app.control.communication.messages.SystemMessageDropdown import SystemMessageDropdown
from app.control.communication.SystemNotificationDropdown import SystemNotificationDropdown
from app.control.SearchBox import SearchBox
from app.lib.menu.AdiantiMenuBuilder import AdiantiMenuBuilder
from app.lib.util.ApplicationTranslator import _t
from app.service.auth.ApplicationAuthenticationService import ApplicationAuthenticationService
from app.service.log.acesso import quem_personifica
from nucleo.core import AdiantiApplicationConfig
from nucleo.core.permissao import classe_de_login
from nucleo.registry import TSession
from nucleo.widget.util import TActionLink, TDropDown

_MENUS = Path(__file__).resolve().parent / "config"

# página de quem ainda não entrou, e a opção de `permission` que a liga
_DESLIGAVEIS = {
    "SystemRegistrationForm": "user_register",
    "SystemRequestPasswordResetForm": "reset_password",
}


def casca() -> dict[str, Any]:
    geral = AdiantiApplicationConfig.get().get("general", {})
    nome = str(geral.get("title") or "")
    partes: dict[str, Any] = {"app": {"name": nome}, "company": {"name": nome}, "footer": {"left": nome}}
    if not ApplicationAuthenticationService.check_session():
        if str(geral.get("public_view")) != "1":
            return {**partes, "menu": [], "home": {"class": classe_de_login()}}
        return {
            **partes,
            "public": ["toolbar"],
            "menu": _menu("menu-public.xml"),
            "toolbar": _atalhos("menu-top-public.xml"),
            "home": {"class": geral.get("public_entry") or classe_de_login()},
        }
    unidade = TSession.get_value("userunitname")
    nome_da_pessoa, voltar = TSession.get_value("username"), []
    faixa: dict[str, Any] = {}
    if abriu := quem_personifica():  # sempre à vista: o que for feito aqui sai no nome de outra pessoa
        texto = _t("You are in the account of ^1", nome_da_pessoa)
        nome_da_pessoa = _t("^1 (opened by ^2)", nome_da_pessoa, abriu)
        voltar = [_item("Back to my account", "fas:user-check", "LoginForm", "on_end_impersonation", True)]
        faixa = {"notice": {"text": texto, "icon": "fas:user-secret", "action": voltar[0]}}
    avisos = {
        "notifications": SystemNotificationDropdown.get_data(),
        "messages": SystemMessageDropdown.get_data(),
    }
    busca = [SearchBox().form.show()] if _na_barra("has_program_search") else []
    suporte = []
    if _na_barra("has_support_form") and SystemSupportForm.get_support_mail():
        suporte = [_item("Open ticket", "far:life-ring", "SystemSupportForm", "")]
    return {
        **partes,
        **faixa,
        **{icone: dados for icone, dados in avisos.items() if dados is not None},  # sem programa, sem ícone
        "company": {"name": unidade or nome},
        "menu": _menu("menu.xml"),
        "toolbar": [*busca, *_atalhos("menu-top.xml")],
        "home": {"class": TSession.get_value("frontpage") or VAZIA},
        "user": {
            "name": nome_da_pessoa,
            "email": TSession.get_value("usermail"),
            "role": TSession.get_value("login"),
            "menu": [
                *voltar,
                _item("Profile", "far:user", "SystemProfileView", "on_load"),
                _item("Two factor authentication", "fas:shield-halved", "SystemProfile2FAForm", "on_load"),
                *suporte,
                _item("Reload permissions", "fas:rotate", "LoginForm", "reload_permissions", grava=True),
                _item("Log out", "fas:right-from-bracket", "LoginForm", "on_logout", grava=True),
            ],
        },
    }


def _na_barra(opcao: str) -> bool:
    return str(AdiantiApplicationConfig.get().get("template", {}).get("navbar", {}).get(opcao)) == "1"


def _item(rotulo: str, icone: str, classe: str, metodo: str, grava: bool = False) -> dict[str, Any]:
    acao = {"class": classe, "method": metodo, "static": grava, "post": grava}
    return {"label": _t(rotulo), "icon": icone, "action": acao}


def _menu(arquivo: str) -> list[dict[str, Any]]:
    """O cadastro que a lista abre mantém aceso o item da lista."""
    grupos = AdiantiMenuBuilder.parse(_MENUS / arquivo)
    permissao = AdiantiApplicationConfig.get().get("permission", {})
    desligadas = {c for c, opcao in _DESLIGAVEIS.items() if str(permissao.get(opcao)) != "1"}
    for grupo in grupos:
        if "items" in grupo:
            grupo["items"] = [
                i for i in grupo["items"] if (i.get("action") or {}).get("class") not in desligadas
            ]
        for item in grupo.get("items") or ():
            classe = str((item.get("action") or {}).get("class") or "")
            if classe.endswith("List"):
                item["related"] = [f"{classe.removesuffix('List')}Form"]
    return grupos


def _atalhos(arquivo: str) -> list[Any]:
    nos = []
    for item in AdiantiMenuBuilder.parse_nav_bar(_MENUS / arquivo):
        if item.get("items"):
            lista = TDropDown(item["label"], item.get("icon"))
            for dentro in item["items"]:
                lista.add_item({"kind": "action", **dentro})
            nos.append(lista.show())
        elif item.get("action"):
            atalho = TActionLink(item["label"], icon=item.get("icon")).show() or {}
            nos.append({**atalho, "props": {**atalho["props"], "action": item["action"]}})
    return nos
