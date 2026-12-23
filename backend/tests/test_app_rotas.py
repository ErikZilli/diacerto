"""Endereços curtos: tradução, casca e as rotas que vêm com o template."""

from __future__ import annotations

from typing import Any

import pytest

from app.lib.util.AdiantiRouteTranslator import AdiantiRouteTranslator
from app.partida import ligar_rotas
from nucleo.core import AdiantiCoreApplication
from tests.apoio_app import bancos, bancos_vazios
from tests.apoio_telas import Navegador, config_do_app, navegador


@pytest.mark.parametrize(
    ("url", "curto"),
    [
        ("class=SystemUserList&method=on_reload", "/system-user-list"),
        ("class=SystemUserList", "/system-user-list"),
        ("class=SystemFilesDiff&method=on_reload", "/system-files-diff"),
        ("class=SystemUserForm&method=on_edit&key=2&x=a%20b", "/system-user-edit?key=2&x=a+b"),
        ("method=on_edit&key=2&class=SystemUserForm", "/system-user-edit?key=2"),
        ("class=SystemUserForm&method=on_save", "/?class=SystemUserForm&method=on_save"),
        ("class=SystemUserListX", "/?class=SystemUserListX"),
        ("class=NaoTem&key=1", "/?class=NaoTem&key=1"),
    ],
)
def test_traduz_o_endereco(url: str, curto: str) -> None:
    assert AdiantiRouteTranslator.translate(url) == curto
    if curto.startswith("/?"):
        assert AdiantiRouteTranslator.translate(url, format=False) == url


def test_traduz_os_links_de_um_modelo() -> None:
    modelo = (
        '<a href="/?class=SystemUserForm&amp;method=on_edit&amp;key=2">x</a> <a href="/?class=NaoTem">y</a>'
    )
    assert AdiantiRouteTranslator.translate_template(modelo) == (
        '<a href="/system-user-edit?key=2">x</a> <a href="/?class=NaoTem">y</a>'
    )


def test_casca_so_manda_rotas_com_a_opcao_ligada_e_o_que_a_pessoa_pode(
    navegador: Navegador, config_do_app: dict[str, Any]
) -> None:
    navegador.entrar()
    assert "routes" not in navegador.casca()
    config_do_app["general"]["friendly_urls"] = "1"
    ligar_rotas()
    try:
        rotas = navegador.casca()["routes"]
        assert rotas["system-user-edit"] == {"class": "SystemUserForm", "method": "on_edit"}
        assert rotas["welcome-view"] == {"class": "WelcomeView"}
        navegador("LoginForm", "on_logout", static="1")
        assert set(navegador.casca()["routes"]) == {"login-form"}
    finally:
        AdiantiCoreApplication.set_router(None)


def test_toda_rota_abre_uma_tela(navegador: Navegador) -> None:
    navegador.entrar()
    for rota, acao in AdiantiRouteTranslator.parse_routes().items():
        navegador(acao["class"], acao.get("method", ""), from_url=True)
        # a rota leva a uma tela; sem a chave, a de um registro responde que não achou
        assert navegador.status == 200 or (rota.endswith("-view") and navegador.status == 404), rota
