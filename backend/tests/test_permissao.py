"""Quem pode executar o quê. Padrão: negar."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest

from nucleo.base import TStandardForm, TStandardFormList, TStandardList, TStandardSeek
from nucleo.control import TAction, TPage, TWindow
from nucleo.core import AdiantiApplicationConfig, AdiantiApplicationLoader, AdiantiCoreApplication
from nucleo.core.contexto import escopo_requisicao, requisicao_atual
from nucleo.core.excecoes import PermissaoNegadaError
from nucleo.core.permissao import metodo_publico
from nucleo.registry import TSession

App = AdiantiCoreApplication
chamados: list[Any] = []


class PedidoList(TStandardList):
    def on_reload(self, param: Any = None) -> None:
        chamados.append("on_reload")

    def on_delete(self, param: Any = None) -> None:
        chamados.append("on_delete")

    def delete(self, param: Any = None) -> None:
        chamados.append("delete")

    def on_aprovar(self, param: Any = None) -> None:
        chamados.append("on_aprovar")

    def on_filtrar(self, param: Any = None) -> None:
        chamados.append(param)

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


# --- ADR 0006: o que roda pela rede ------------------------------------------------------------------

_LISTA = {"on_reload", "on_delete", "delete"}
_FORM = {"on_save", "on_edit", "on_clear"}
_DA_REDE: dict[type, set[str]] = {
    TPage: set(),
    TWindow: set(),
    TStandardForm: _FORM,
    TStandardFormList: _FORM | _LISTA,
    TStandardList: _LISTA
    | {"on_search", "on_inline_edit", "on_delete_collection", "delete_collection"}
    | {"on_export_csv", "on_export_xls", "on_export_xml", "on_export_pdf"},
    TStandardSeek: {"on_setup", "on_search", "on_reload", "on_select"},
}


@pytest.mark.parametrize("base", _DA_REDE)
def test_da_heranca_do_framework_so_roda_o_que_esta_marcado(base: type) -> None:
    """Lista fechada: marcar outro método do framework com `metodo_web` tem de ser decisão, não descuido."""
    pagina = type("Pagina", (base,), {})
    assert {nome for nome in dir(pagina) if metodo_publico(pagina, nome)} == _DA_REDE[base]


@pytest.mark.parametrize("base", _DA_REDE)
def test_sobrescrever_metodo_do_framework_nao_o_libera(base: type) -> None:
    def seu(self: Any, param: Any = None) -> None: ...

    herdados = {
        nome: seu for nome in dir(base) if callable(getattr(base, nome)) and not nome.startswith("__")
    }
    pagina = type("Pagina", (base,), {**herdados, "on_seu": seu, "_seu": seu, "__seu": seu})
    assert {nome for nome in dir(pagina) if metodo_publico(pagina, nome)} == _DA_REDE[base] | {"on_seu"}


class NotaList(TStandardList):
    def on_reload(self, param: Any = None) -> None:
        chamados.append("on_reload")

    def delete_collection(self, param: Any = None) -> None:
        chamados.append("delete_collection")


def test_tirar_a_exclusao_tira_tambem_a_de_varios(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(AdiantiApplicationLoader._carregadas, "NotaList", NotaList)
    sessao = {**LOGADO, "programs": {"NotaList": True}}
    assert pedir("NotaList", "delete_collection", sessao)[0] == 200
    chamados.clear()
    for tirado in ("on_delete", "on_delete_collection"):
        sem = {**sessao, "methods": {"NotaList": {tirado: False}}}
        for metodo in ("on_delete_collection", "delete_collection"):
            assert pedir("NotaList", metodo, sem)[0] == 403, (tirado, metodo)
    assert chamados == []


def test_tirar_on_reload_tira_a_abertura_e_a_busca() -> None:
    sem = {**LOGADO, "methods": {"PedidoList": {"on_reload": False}}}
    for metodo in ("", "on_reload", "on_search"):
        assert pedir("PedidoList", metodo, sem)[0] == 403, metodo
    assert chamados == []


def test_execute_segue_as_mesmas_regras_da_rede() -> None:
    TSession.set_value("logged", True)
    TSession.set_value("programs", {"PedidoList": True})
    TSession.set_value("methods", {"PedidoList": {"on_delete": False}})
    with pytest.raises(PermissaoNegadaError):
        App.execute("PedidoList", "delete", {}, "rest")
    App.execute("PedidoList", "on_filtrar", {"a": "(SELECT 1)", "b": ["noesc:x"], "c": "ok"}, "rest")
    assert chamados == [{"a": "", "b": [""], "c": "ok"}]
    App.execute("PedidoList", "delete", {}, "cli")
    assert chamados[1:] == ["delete"], "a linha de comando não depende de permissão"
