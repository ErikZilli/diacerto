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
from app.lib.util.AdiantiRouteTranslator import AdiantiRouteTranslator
from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemPermission import SystemPermission
from app.service.auth.ApplicationAuthenticationService import ApplicationAuthenticationService
from app.service.log.acesso import quem_personifica
from app.service.system.SystemPhotoService import SystemPhotoService
from app.service.system.SystemThemeService import SystemThemeService
from nucleo.core import AdiantiApplicationConfig, AdiantiCoreApplication
from nucleo.core.permissao import classe_de_login
from nucleo.registry import TSession
from nucleo.widget.util import TActionLink

_MENUS = Path(__file__).resolve().parent / "config"

# página de quem ainda não entrou, e a opção de `permission` que a liga
_DESLIGAVEIS = {
    "SystemRegistrationForm": "user_register",
    "SystemRequestPasswordResetForm": "reset_password",
}
_ATALHOS = (
    ("has_docs", "Documents", "far:folder", "SystemDriveList"),
    ("has_contacts", "Contacts", "far:address-card", "SystemContactsList"),
    ("has_news", "News", "fas:rss", "SystemPostFeedView"),
    ("has_wiki", "Manuals", "fas:book", "SystemWikiSearchList"),
)


def casca() -> dict[str, Any]:
    rotas = {}
    if AdiantiCoreApplication.get_router():
        rotas = {
            rota: acao
            for rota, acao in AdiantiRouteTranslator.parse_routes().items()
            if AdiantiCoreApplication.pode_executar(acao["class"], acao.get("method", ""))
        }
    return {**_casca(), **({"routes": rotas} if rotas else {})}


def _casca() -> dict[str, Any]:
    geral = AdiantiApplicationConfig.get().get("general", {})
    nome = str(geral.get("title") or "")
    partes: dict[str, Any] = {
        "app": {"name": nome},
        "company": {"name": nome},
        "theme": SystemThemeService.get_data(),
    }
    if not ApplicationAuthenticationService.check_session():
        if str(geral.get("public_view")) != "1":
            return {**partes, "footer": {"left": nome}, "menu": [], "home": {"class": classe_de_login()}}
        return {
            **partes,
            "public": ["toolbar"],
            "menu": _menu("menu-public.xml"),
            "toolbar": _barra("menu-top-public.xml"),
            "footer": _rodape(nome, "menu-bottom-public.xml"),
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
    if SystemSupportForm.is_available():
        suporte = [_item("Open ticket", "far:life-ring", "SystemSupportForm", "")]
    return {
        **partes,
        **faixa,
        **{icone: dados for icone, dados in avisos.items() if dados is not None},  # sem programa, sem ícone
        "company": {"name": unidade or nome},
        "menu": _menu("menu.xml"),
        "toolbar": [*busca, *_barra("menu-top.xml")],
        "footer": _rodape(nome, "menu-bottom.xml"),
        "home": {"class": TSession.get_value("frontpage") or VAZIA},
        "user": {
            "name": nome_da_pessoa,
            "email": TSession.get_value("usermail"),
            "role": TSession.get_value("login"),
            "photo": SystemPhotoService.get_url(TSession.get_value("userid")),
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
    desligadas = _desligadas()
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


def _barra(arquivo: str) -> list[Any]:
    return AdiantiMenuBuilder.parse_nav_bar(_MENUS / arquivo, _desligadas())


def _rodape(nome: str, arquivo: str) -> dict[str, Any]:
    """O menu do rodapé e os atalhos que o tema da origem põe na casca, conforme `template.navbar`."""
    links = []
    for opcao, texto, icone, classe in _ATALHOS:
        if _na_barra(opcao) and TSession.get_value("logged") and SystemPermission.check_permission(classe):
            links.append(_link(texto, icone, classe))
    itens = [*_barra(arquivo), *links]
    return {"left": nome, **({"items": itens} if itens else {})}


def _link(texto: str, icone: str, classe: str) -> dict[str, Any]:
    no = TActionLink(_t(texto), icon=icone).show() or {}
    return {**no, "props": {**no["props"], "action": {"class": classe}}}


def _desligadas() -> set[str]:
    permissao = AdiantiApplicationConfig.get().get("permission", {})
    return {classe for classe, opcao in _DESLIGAVEIS.items() if str(permissao.get(opcao)) != "1"}
