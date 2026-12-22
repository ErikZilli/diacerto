"""Quem pode executar o quê. Padrão: negar."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest

from nucleo.base import TStandardList
from nucleo.control import TAction, TPage
from nucleo.core import AdiantiApplicationConfig, AdiantiApplicationLoader, AdiantiCoreApplication
from nucleo.core.contexto import escopo_requisicao, requisicao_atual
from nucleo.registry import TSession

App = AdiantiCoreApplication
chamados: list[str] = []


class PedidoList(TStandardList):
    def on_reload(self, param: Any = None) -> None:
        chamados.append("on_reload")

    def on_delete(self, param: Any = None) -> None:
        chamados.append("on_delete")

    def delete(self, param: Any = None) -> None:
        chamados.append("delete")

    def on_aprovar(self, param: Any = None) -> None:
        chamados.append("on_aprovar")

    def _interno(self, param: Any = None) -> None:
        chamados.append("_interno")


class OutraPage(TPage):
    pass


@pytest.fixture(autouse=True)
def paginas(monkeypatch: pytest.MonkeyPatch) -> None:
    chamados.clear()
    for classe in (PedidoList, OutraPage):
        monkeypatch.setitem(AdiantiApplicationLoader._carregadas, classe.__name__, classe)


def pedir(
    classe: str, metodo: str = "", sessao: dict[str, Any] | None = None, from_url: bool = False
) -> tuple[int, dict[str, Any]]:
    with escopo_requisicao({"class": classe, "method": metodo}) as requisicao:
        for chave, valor in (sessao or {}).items():
            TSession.set_value(chave, valor)
        requisicao.from_url = from_url
        envelope = App.run()
        return requisicao_atual().status, envelope


LOGADO = {"logged": True, "login": "ana", "programs": {"PedidoList": True}}


def test_sem_login_vai_para_o_login() -> None:
    status, envelope = pedir("PedidoList", "on_reload")
    assert status == 401 and envelope["page"] is None
    assert envelope["commands"][0]["command"] == "load_page"
    assert envelope["commands"][0]["action"]["class"] == "LoginForm"
    assert chamados == []


def test_permissao_na_sessao_sem_login_nao_vale() -> None:
    assert pedir("PedidoList", "on_reload", {"programs": {"PedidoList": True}})[0] == 401


@pytest.mark.parametrize("metodo", ["", "on_reload", "on_aprovar", "on_delete", "delete"])
def test_classe_liberada(metodo: str) -> None:
    status, envelope = pedir("PedidoList", metodo, LOGADO)
    assert status == 200 and envelope["page"]["class"] == "PedidoList"
    assert not metodo or metodo in chamados


@pytest.mark.parametrize("metodo", ["", "on_reload", "on_aprovar"])
def test_classe_fora_da_lista_e_negada_antes_de_rodar(metodo: str) -> None:
    status, envelope = pedir("OutraPage", metodo, LOGADO)
    assert status == 403 and envelope["page"] is None and chamados == []


def test_classe_que_nao_existe_responde_igual_a_proibida() -> None:
    """Quem não tem permissão não descobre quais classes existem."""
    assert pedir("NaoExiste", "x", LOGADO)[0] == pedir("OutraPage", "x", LOGADO)[0] == 403


@pytest.mark.parametrize("metodo", ["on_delete", "delete"])
def test_restricao_de_metodo_vale_para_a_exclusao_inteira(metodo: str) -> None:
    sessao = {**LOGADO, "methods": {"PedidoList": {"on_delete": False}}}
    assert pedir("PedidoList", metodo, sessao)[0] == 403
    assert chamados == []
    assert pedir("PedidoList", "on_reload", sessao)[0] == 200


@pytest.mark.parametrize(
    "metodo",
    [
        "set_criteria",
        "set_database",
        "export_to_csv",
        "show",
        "run",
        "add",
        "clear_filters",
        "_interno",
        "__init__",
    ],
)
def test_metodo_do_framework_sem_marca_nao_roda_pela_rede(metodo: str) -> None:
    status, _ = pedir("PedidoList", metodo, LOGADO)
    assert status == 404 and chamados == []


def test_link_so_le() -> None:
    assert pedir("PedidoList", "on_reload", LOGADO, from_url=True)[0] == 200
    chamados.clear()
    for metodo in ("on_aprovar", "on_delete", "delete", "on_save", "on_inline_edit"):
        assert pedir("PedidoList", metodo, LOGADO, from_url=True)[0] in (403, 404), metodo
    assert chamados == []


def test_execute_confere_permissao_menos_na_linha_de_comando() -> None:
    with pytest.raises(Exception, match="sessão"):
        App.execute("PedidoList", "on_aprovar", {})
    with pytest.raises(Exception, match="sessão"):
        App.execute("PedidoList", "on_aprovar", {}, "rest")
    App.execute("PedidoList", "on_aprovar", {}, "cli")
    assert chamados == ["on_aprovar"]


def test_regra_da_aplicacao_substitui_a_da_sessao() -> None:
    regra: Callable[[str, str], bool] = lambda classe, metodo: metodo != "on_aprovar"  # noqa: E731
    App.set_action_verification(regra)
    try:
        assert pedir("PedidoList", "on_reload")[0] == 200
        assert pedir("PedidoList", "on_aprovar", LOGADO)[0] == 403
        assert TAction(["PedidoList", "on_aprovar"]).to_json() == {"disabled": True}
    finally:
        App.set_action_verification(None)


def test_classe_publica_dispensa_login() -> None:
    config = {"general": {"debug": "1"}, "permission": {"public_classes": ["OutraPage"]}}
    AdiantiApplicationConfig.load(config)
    assert pedir("OutraPage")[0] == 200
    assert pedir("PedidoList")[0] == 401
