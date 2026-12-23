import importlib
import json
import sys
from pathlib import Path
from typing import Any

import pytest

from nucleo.core import (
    AdiantiApplicationConfig,
    AdiantiApplicationLoader,
    AdiantiClassMap,
    AdiantiCoreApplication,
    AdiantiCoreLoader,
    AdiantiHelpers,
    AdiantiTemplateParser,
    escopo_requisicao,
)
from nucleo.core.excecoes import NucleoError
from nucleo.registry import TSession

App = AdiantiCoreApplication


def liberar(*classes: str, **geral: str) -> None:
    config = {"general": {"debug": "1", **geral}, "permission": {"public_classes": classes}}
    AdiantiApplicationConfig.load(config)


@pytest.fixture
def app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Aplicação de mentira em um pacote só deste teste."""
    raiz = tmp_path / f"app_{tmp_path.name}"
    arquivos = {
        "control/vendas/VendaList.py": """
class VendaList:
    def __init__(self, param=None):
        self.param = param
    def show(self, param=None):
        return {"type": "TPage", "q": param.get("q")}
    def on_edit(self, param):
        return ("instancia", param["id"])
    @staticmethod
    def on_change(param):
        return ("estatico", param["id"])
    def on_falha(self, param):
        raise RuntimeError("detalhe interno")
    def _secreto(self, param):
        return 1
    atributo = 5
""",
        "model/Venda.py": """
from nucleo.database import TRecord
class Venda(TRecord):
    TABLENAME = "venda"
""",
        "service/Registro.py": """
class Registro:
    chamadas = []
    @classmethod
    def register(cls, endpoint, duracao):
        cls.chamadas.append(endpoint)
        return "log-1"
""",
        "control/SemClasse.py": "x = 1\n",
    }
    for nome, codigo in arquivos.items():
        (raiz / nome).parent.mkdir(parents=True, exist_ok=True)
        (raiz / nome).write_text(codigo, "utf-8")
    AdiantiApplicationLoader.set_root(raiz)
    liberar("VendaList", "Venda", "Nada", "TRecord", "TTransaction", "TDatabase")
    yield raiz
    AdiantiApplicationLoader.set_root("app")
    for modulo in [m for m in sys.modules if m.startswith(raiz.name)]:
        del sys.modules[modulo]
    sys.path[:] = [p for p in sys.path if p != str(tmp_path)]


def test_autoload(app: Path) -> None:
    classe = AdiantiApplicationLoader.autoload("VendaList")
    assert classe is not None and classe.__name__ == "VendaList"
    assert classe is AdiantiApplicationLoader.autoload("VendaList")
    assert sys.modules[f"{app.name}.control.vendas.VendaList"].VendaList is classe
    assert AdiantiApplicationLoader.is_loaded_class("VendaList")
    assert "VendaList" in AdiantiApplicationLoader.get_loaded_classes()
    for ruim in ("NaoExiste", "SemClasse", "../x", "os.path", ""):
        assert AdiantiApplicationLoader.autoload(ruim) is None


def test_aplicacao_dentro_de_outro_pacote(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A classe achada pelo nome e a do import são a mesma: sem o pacote, seriam duas."""
    pasta = tmp_path / "varios_exemplos" / "loja" / "model"
    pasta.mkdir(parents=True)
    (pasta / "Doce.py").write_text("class Doce: pass\n", "utf-8")
    monkeypatch.setattr(sys, "path", [*sys.path])
    AdiantiApplicationLoader.set_root(pasta.parent, "varios_exemplos.loja")
    try:
        classe = AdiantiApplicationLoader.autoload("Doce")
        assert classe is importlib.import_module("varios_exemplos.loja.model.Doce").Doce
        assert str(tmp_path) in sys.path and str(pasta.parent.parent) not in sys.path
    finally:
        AdiantiApplicationLoader.set_root("app")
        for modulo in [m for m in sys.modules if m.startswith("varios_exemplos")]:
            del sys.modules[modulo]


def test_core_loader_e_mapa(app: Path) -> None:
    AdiantiCoreLoader.load_class_map()
    from nucleo.database import TFilter

    assert AdiantiCoreLoader.autoload("TFilter") is TFilter
    assert AdiantiCoreLoader.autoload("TAdiantiCoreTranslator") is AdiantiCoreLoader.autoload(
        "AdiantiCoreTranslator"
    )
    assert AdiantiCoreLoader.autoload("VendaList").__name__ == "VendaList"
    assert AdiantiCoreLoader.autoload("Nada") is None
    AdiantiCoreLoader.set_class_path("Apelido", "nucleo.database.tfilter:TFilter")
    assert AdiantiCoreLoader.autoload("Apelido") is TFilter
    AdiantiCoreLoader.load_class_map()


def test_mapa_aponta_para_classes_que_existem() -> None:
    for nome in AdiantiClassMap.get_map():
        assert AdiantiCoreLoader.legacy_autoload(nome) is not None, nome
    assert "TRecord" in AdiantiClassMap.get_internal_classes()
    assert not set(AdiantiClassMap.get_allowed_classes()) & set(AdiantiClassMap.get_internal_classes())


def test_execute(app: Path) -> None:
    assert App.execute("VendaList", "on_edit", {"id": 1}) == ("instancia", 1)
    assert App.execute("VendaList", "on_change", {"id": 2}) == ("estatico", 2)
    assert App.get_request_id()


@pytest.mark.parametrize(
    ("classe", "metodo"),
    [
        ("Nada", "x"),
        ("VendaList", "nada"),
        ("VendaList", "_secreto"),
        ("VendaList", "__init__"),
        ("VendaList", "atributo"),
        ("Venda", "delete"),
        ("TRecord", "delete"),
        ("TTransaction", "open"),
        ("TDatabase", "drop_table"),
    ],
)
def test_execute_recusa(app: Path, classe: str, metodo: str) -> None:
    with pytest.raises(NucleoError):
        App.execute(classe, metodo, {})


def test_strict_request(app: Path) -> None:
    liberar("VendaList", strict_request="1")
    with pytest.raises(NucleoError, match="AdiantiRestService"):
        App.execute("VendaList", "on_edit", {"id": 1}, "rest")


def test_registro_de_requisicao(app: Path) -> None:
    liberar("VendaList", request_log="1", request_log_service="Registro", request_log_types="web,rest")
    App.execute("VendaList", "on_edit", {"id": 1}, "rest")
    assert App.get_request_id() == "log-1"
    App.execute("VendaList", "on_edit", {"id": 1}, "cli")
    chamadas = AdiantiApplicationLoader.autoload("Registro").chamadas  # type: ignore[union-attr]
    assert chamadas == ["rest"]


def test_run_mostra_a_pagina(app: Path) -> None:
    with escopo_requisicao({"class": "VendaList", "q": "ana"}):
        envelope = App.run()
    assert envelope["page"] == {"class": "VendaList", "title": None, "tree": {"type": "TPage", "q": "ana"}}
    assert (envelope["version"], envelope["commands"], envelope["errors"]) == (1, [], None)


def test_run_estatico_nao_devolve_pagina(app: Path) -> None:
    with escopo_requisicao({"class": "VendaList", "method": "on_change", "static": "1", "id": 1}):
        assert App.run()["page"] is None


@pytest.mark.parametrize(("debug", "aparece"), [(True, True), (False, False)])
def test_run_transforma_erro_em_mensagem(app: Path, debug: bool, aparece: bool) -> None:
    with escopo_requisicao({"class": "VendaList", "method": "on_falha", "static": "1"}):
        [comando] = App.run(debug)["commands"]
    assert (comando["command"], comando["kind"]) == ("message", "error")
    assert ("detalhe interno" in comando["text"]) is aparece


def test_run_classe_que_nao_existe(app: Path) -> None:
    with escopo_requisicao({"class": "Nada"}):
        [comando] = App.run()["commands"]
    assert "Nada" in comando["text"]


def test_filter_input_em_qualquer_nivel() -> None:
    with escopo_requisicao(
        {"a": "(select 1)", "b": ["NOESC:x", "ok"], "c": {"d": [{"e": "(SELECT 2)"}]}, "f": 1}
    ) as r:
        App.filter_input()
        assert r.params == {"a": "", "b": ["", "ok"], "c": {"d": [{"e": ""}]}, "f": 1}


def test_comandos_de_navegacao(requisicao: Any) -> None:
    App.load_page("X", "on_y", {"id": 3, "static": "1", "class": "Z"})
    App.goto_page("X")
    App.execute_method("X", "m")
    App.load_page_simple("X")
    App.post_exec("X", "m", {"a": 1})
    App.post_data("form_x", "X", "m", {"method": "q", "b": 2})
    App.reload()
    acao = {"class": "X", "method": None, "params": {}, "static": False, "post": False}
    assert requisicao.comandos == [
        {
            "command": "load_page",
            "action": {**acao, "method": "on_y", "params": {"id": 3, "previous_class": "Z"}},
        },
        {"command": "load_page", "action": acao},
        {"command": "load_page", "action": {**acao, "method": "m"}},
        {"command": "load_page", "action": {**acao, "register_state": False}},
        {"command": "load_page", "action": {**acao, "method": "m", "params": {"a": 1}, "post": True}},
        {
            "command": "load_page",
            "action": {**acao, "method": "m", "params": {"b": 2}, "post": True},
            "form": "form_x",
        },
        {"command": "reload"},
    ]


def test_load_page_url(requisicao: Any) -> None:
    App.load_page_url("index.php?class=X&method=m&id=3")
    assert requisicao.comandos[0]["action"]["class"] == "X"
    assert requisicao.comandos[0]["action"]["params"] == {"id": "3"}


def test_build_http_query_e_rota() -> None:
    assert App.build_http_query("X", "m", {"a": "b c"}) == "/?class=X&method=m&a=b+c"
    App.set_router(lambda query, curta: "/vendas")
    try:
        assert App.build_http_query("X", None, {"a": 1}) == "/vendas?a=1"
        assert App.get_router() is not None
    finally:
        App.set_router(None)


def test_verificacao_de_acao() -> None:
    App.set_action_verification(lambda classe, acao: False)
    try:
        assert App.get_action_verification()("X", "y") is False  # type: ignore[misc]
    finally:
        App.set_action_verification(None)


def test_cabecalhos_url_e_debug() -> None:
    with escopo_requisicao(headers={"x-abc": "1"}, url="https://loja.com/app/"):
        assert App.get_headers() == {"X-Abc": "1"}
        assert App.get_system_url() == "https://loja.com/app"
        assert App.get_debug_mode() is True


def test_a_dump_global(requisicao: Any) -> None:
    AdiantiHelpers.register()
    a_dump({"a": 1}, "titulo")  # type: ignore[name-defined]  # noqa: F821
    assert requisicao.comandos[0]["text"] == "{'a': 1}"
    assert requisicao.comandos[0]["title"] == "titulo"


def test_template_parser_escapa_a_sessao() -> None:
    AdiantiApplicationConfig.load(
        {"general": {"application": "loja", "title": "Loja", "theme": "t"}, "template": {"x": "</script>"}}
    )
    TSession.set_value("login", "ana")
    TSession.set_value("username", "<b>Ana</b>")
    modelo = "{title}|{username}|<!--[IFADMIN]-->x<!--[/IFADMIN]-->|{template_options}|{adianti_options}"
    titulo, usuario, admin, opcoes, nucleo = AdiantiTemplateParser.parse(modelo).split("|")
    assert (titulo, usuario, admin) == ("Loja", "&lt;b&gt;Ana&lt;/b&gt;", "<!--x-->")
    assert "</script>" not in opcoes and json.loads(opcoes) == {"x": "</script>"}
    assert json.loads(nucleo)["application"] == "loja"
    TSession.set_value("login", "admin")
    assert AdiantiTemplateParser.parse("<!--[IFADMIN]-->x") == "<!--[IFADMIN]-->x"
