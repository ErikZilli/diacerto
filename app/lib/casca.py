"""O que fica em volta das páginas do template: menu, barra do topo, usuário e rodapé.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.control.admin.SystemSupportForm import SystemSupportForm
from app.control.communication.messages.SystemMessageDropdown import SystemMessageDropdown
from app.control.communication.SystemNotificationDropdown import SystemNotificationDropdown
from app.control.SearchBox import SearchBox
from app.lib.control.admin.etapas import VAZIA
from app.lib.menu import MENUS
from app.lib.menu.AdiantiMenuBuilder import AdiantiMenuBuilder
from app.lib.util.AdiantiRouteTranslator import AdiantiRouteTranslator
from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemPermission import SystemPermission
from app.model.communication.alcance import administra
from app.service.auth.ApplicationAuthenticationService import ApplicationAuthenticationService
from app.service.auth.SystemPasswordService import SENHA_PADRAO
from app.service.log.acesso import quem_personifica
from app.service.system.SystemPhotoService import SystemPhotoService
from app.service.system.SystemThemeService import SystemThemeService
from nucleo.core import AdiantiApplicationConfig, AdiantiCoreApplication
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.permissao import classe_de_login
from nucleo.registry import TSession
from nucleo.widget.util import TActionLink

# página de quem ainda não entrou, e a opção de `permission` que a liga
_DESLIGAVEIS = {
    "SystemRegistrationForm": "user_register",
    "SystemRequestPasswordResetForm": "reset_password",
}
# botões da barra do topo: a opção de `template.navbar`, o texto, o ícone e a tela
_NO_TOPO = (
    ("has_docs", "Documents", "far:folder", "SystemDriveList"),
    ("has_contacts", "Contacts", "far:address-card", "SystemContactsList"),
)
# no rodapé, só para quem administra. No celular não aparecem
_DE_QUEM_ADMINISTRA = (
    ("Database", "fas:database", "SystemDataBrowser"),
    ("Framework", "fas:sitemap", "SystemFilesDiff"),
    ("System", "fas:microchip", "SystemInformationView"),
)
_NO_RODAPE = (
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
        "language": AdiantiCoreTranslator.get_language(),
        "theme": SystemThemeService.get_data(),
    }
    partes["layout"] = _disposicao()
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
    elif TSession.get_value(SENHA_PADRAO):  # só em desenvolvimento e na demonstração
        trocar = _item("Change password", "fas:key", "SystemProfileForm", "on_edit")
        texto = _t("This account uses the default password")
        faixa = {"notice": {"text": texto, "icon": "fas:key", "always": True, "action": trocar}}
    avisos = {
        "notifications": SystemNotificationDropdown.get_data() if _na_barra("has_notifications") else None,
        "messages": SystemMessageDropdown.get_data() if _na_barra("has_messages") else None,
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
        "shortcuts": [
            _item(texto, icone, classe, "")
            for opcao, texto, icone, classe in _NO_TOPO
            if _pode(opcao, classe)
        ],
        "footer": _rodape(unidade or nome, "menu-bottom.xml"),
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


def _disposicao() -> dict[str, Any]:
    """Como a casca se arruma, conforme `template.navbar`. Só vem o que sai do comum."""
    barra = AdiantiApplicationConfig.get().get("template", {}).get("navbar", {})
    ligadas = {
        nome: True
        for nome, opcao in (
            ("master_menu", "has_master_menu"),
            ("always_collapse", "always_collapse"),
            ("only_top_menu", "only_top_menu"),
            ("page_tabs", "allow_page_tabs"),
        )
        if _na_barra(opcao)
    }
    if TSession.get_value("logged") and administra(TSession.get_value("userid")):
        ligadas["trace"] = True  # painel com o último pedido, para quem cuida do sistema
    escondidas = {
        nome: "hidden"
        for nome, opcao in (("header", "header_display"), ("footer", "footer_display"))
        if barra.get(opcao) == "hidden"
    }
    return {**ligadas, **escondidas}


def _pode(opcao: str, classe: str) -> bool:
    return bool(
        _na_barra(opcao) and TSession.get_value("logged") and SystemPermission.check_permission(classe)
    )


def _item(rotulo: str, icone: str, classe: str, metodo: str, grava: bool = False) -> dict[str, Any]:
    acao = {"class": classe, "method": metodo, "static": grava, "post": grava}
    return {"label": _t(rotulo), "icon": icone, "action": acao}


def _menu(arquivo: str) -> list[dict[str, Any]]:
    """O cadastro que a lista abre mantém aceso o item da lista."""
    grupos = AdiantiMenuBuilder.parse(MENUS / arquivo)
    desligadas = _desligadas()
    return _arrumar(grupos, desligadas)


def _arrumar(itens: list[dict[str, Any]], desligadas: set[str]) -> list[dict[str, Any]]:
    ficam = []
    for item in itens:
        classe = str((item.get("action") or {}).get("class") or "")
        if classe in desligadas:
            continue
        if classe.endswith("List"):
            item["related"] = [f"{classe.removesuffix('List')}Form"]
        if "items" in item:
            item["items"] = _arrumar(item["items"], desligadas)
        ficam.append(item)
    return ficam


def _barra(arquivo: str) -> list[Any]:
    return AdiantiMenuBuilder.parse_nav_bar(MENUS / arquivo, _desligadas())


def _rodape(nome: str, arquivo: str) -> dict[str, Any]:
    """O menu do rodapé e os atalhos que o tema da origem põe na casca, conforme `template.navbar`."""
    links = [
        _link(texto, icone, classe) for opcao, texto, icone, classe in _NO_RODAPE if _pode(opcao, classe)
    ]
    if TSession.get_value("logged") and administra(TSession.get_value("userid")):
        de_admin = [a for a in _DE_QUEM_ADMINISTRA if SystemPermission.check_permission(a[2])]
        links = [_link(*atalho, estilo="hide-mobile") for atalho in de_admin] + links
    itens = [*_barra(arquivo), *links]
    return {"left": nome, **({"items": itens} if itens else {})}


def _link(texto: str, icone: str, classe: str, estilo: str = "") -> dict[str, Any]:
    link = TActionLink(_t(texto), icon=icone)
    if estilo:
        link.add_style_class(estilo)
    no = link.show() or {}
    return {**no, "props": {**no["props"], "action": {"class": classe}}}


def _desligadas() -> set[str]:
    permissao = AdiantiApplicationConfig.get().get("permission", {})
    return {classe for classe, opcao in _DESLIGAVEIS.items() if str(permissao.get(opcao)) != "1"}
