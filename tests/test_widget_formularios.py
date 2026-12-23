"""JSON dos formulários e dos wrappers, conforme as seções 2, 11, 15 e 19 do contrato."""

from __future__ import annotations

from typing import Any

import pytest

from nucleo.control import TAction, TPage
from nucleo.core import AdiantiApplicationConfig, AdiantiApplicationLoader
from nucleo.core.contexto import escopo_requisicao
from nucleo.core.excecoes import NucleoError, ValidacaoError
from nucleo.util.std_class import StdClass
from nucleo.validator import TMinValueValidator, TRequiredValidator
from nucleo.widget.container import TNotebook
from nucleo.widget.datagrid import TDataGridAction
from nucleo.widget.form import (
    TButton,
    TCombo,
    TDate,
    TEntry,
    TFieldList,
    TForm,
    THidden,
    TLabel,
    TModalForm,
    TNumeric,
)
from nucleo.widget.wrapper import TQuickForm, TQuickGrid, TQuickNotebookForm
from nucleo.wrapper import BootstrapFormBuilder, BootstrapFormWrapper, BootstrapNotebookWrapper


class TelaPage(TPage):
    def on_ver(self, param: Any) -> None: ...

    @staticmethod
    def on_mudar(param: Any) -> None: ...


VER = {"class": "TelaPage", "method": "on_ver", "params": {}, "static": False}
MUDAR = {**VER, "method": "on_mudar", "static": True, "post": True}


@pytest.fixture(autouse=True)
def tela(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(AdiantiApplicationLoader._carregadas, "TelaPage", TelaPage)
    AdiantiApplicationConfig.load(
        {
            "general": {"application": "teste", "debug": "1", "seed": "x" * 40},
            "permission": {"public_classes": ["TelaPage"]},
        }
    )


def ver() -> TAction:
    return TAction([TelaPage, "on_ver"])


def mudar() -> TAction:
    return TAction([TelaPage, "on_mudar"])


def props(no: Any, tipo: str | None = None) -> dict[str, Any]:
    desenho = no.show()
    assert desenho is not None and tipo in (None, desenho["type"])
    return desenho["props"]


# --- TForm -------------------------------------------------------------------------------------------


def test_form_guarda_encontra_e_troca_conteudo() -> None:
    form = TForm("f")
    nome = TEntry("nome")
    form.add(nome, is_field=True)
    assert form.get_field("nome") is nome and form.get_child() is nome
    assert TForm.get_form_by_name("f") is form and TForm.get_form_by_name("g") is None
    form.pack("a", "b")
    assert form.show() == {"type": "TForm", "props": {"name": "f"}, "children": ["a", "b"]}
    form.set_virtual_property("aba", 2)
    assert form.get_virtual_property("aba") == 2 and form.get_virtual_property("x") is None
    form.del_fields()
    assert form.get_fields() == {}


def test_get_values_com_os_textos() -> None:
    form, combo = TForm("f"), TCombo("uf")
    combo.add_items({"SC": "Santa Catarina"})
    combo.set_value("SC")
    form.add_field(combo)
    assert form.get_values().uf == "SC"
    assert form.get_values(with_options=True).uf == "Santa Catarina"


def test_classe_do_projeto_sai_com_o_tipo_do_nucleo() -> None:
    class MeuForm(TForm): ...

    assert props(MeuForm("f"), "TForm") == {"name": "f"}


# --- TFieldList --------------------------------------------------------------------------------------


def lista() -> TFieldList:
    itens = TFieldList("itens")
    produto, valor = TEntry("produto"), TNumeric("valor", 2, ",", ".", True)
    produto.add_validation("Produto", TRequiredValidator())
    valor.add_validation("Valor", TMinValueValidator(), [1])
    itens.add_field("Código", THidden("codigo"), {"uniqid": True})
    itens.add_field(TLabel("Produto"), produto, {"width": "60%"})
    itens.add_field("Valor", valor, {"sum": True})
    return itens


def test_lista_de_campos() -> None:
    itens = lista()
    itens.add_header()
    itens.enable_sorting()
    itens.make_scrollable(200)
    itens.add_detail(StdClass(codigo="a1", produto="Tapete", valor="99.90"))
    itens.add_detail(StdClass(produto="x"), lambda campo: campo.set_value("trocado"))
    itens.add_clone_action(mudar())
    itens.set_remove_action(mudar())
    itens.set_sort_action(mudar())
    itens.set_total_update_action(mudar())
    itens.add_button_action(mudar(), "fas:eye", "Ver")
    itens.add_button_function("copiar", "fas:copy", "Copiar")
    p = props(itens, "TFieldList")
    assert [{k: v for k, v in c.items() if k != "field"} for c in p["fields"]] == [
        {"label": "Código", "uniqid": True},
        {"label": "Produto", "width": "60%"},
        {"label": "Valor", "sum": True},
    ]
    assert [c["field"]["type"] for c in p["fields"]] == ["THidden", "TEntry", "TNumeric"]
    assert p["fields"][1]["field"]["props"]["name"] == "produto"
    assert p["rows"][0] == {"codigo": "a1", "produto": "Tapete", "valor": "99.90"}
    assert p["rows"][1]["produto"] == "trocado"
    assert (p["sortable"], p["removable"], p["clonable"], p["header"]) == (True, True, True, True)
    assert p["height"] == 200 and "value" not in p
    assert p["row_actions"] == [
        {"title": "Ver", "icon": "fas:eye", "action": MUDAR},
        {"title": "Copiar", "icon": "fas:copy", "function": "copiar"},
    ]
    for acao in ("clone_action", "remove_action", "sort_action", "total_update_action"):
        assert p[acao] == MUDAR
    with pytest.raises(NucleoError):
        itens.set_sort_action(ver())
    with pytest.raises(NucleoError, match="produto"):
        itens.add_field("De novo", TEntry("produto"))


def test_lista_de_campos_no_formulario() -> None:
    form, itens = TForm("f"), lista()
    form.add_field(itens)
    linhas = [
        {"produto": "Tapete", "valor": "1.234,50", "codigo": "a", "admin": "1"},
        {"produto": "", "valor": "0,10"},
        "lixo",
    ]
    with escopo_requisicao({"itens": linhas}):
        primeira, segunda = form.get_data().itens
        assert dict(iter(primeira)) == {"codigo": "a", "produto": "Tapete", "valor": "1234.50"}
        assert dict(iter(segunda)) == {"codigo": "", "produto": "", "valor": "0.10"}
        assert itens.get_row_count("produto") == 1 and itens.get_row_count("valor") == 2
        with pytest.raises(ValidacaoError) as erro:
            form.validate()
    assert set(erro.value.campos) == {"itens.1.produto", "itens.1.valor"}
    assert "Linha 2" in erro.value.campos["itens.1.produto"][0]
    assert [linha.produto for linha in itens.get_value()] == ["Tapete", ""]
    for enviado in ({}, {"itens": ""}, {"itens": {"0": {}}}):
        with escopo_requisicao(enviado):
            assert itens.get_post_data() == []


def test_lista_de_campos_sem_linha_vazia_e_com_prefixo() -> None:
    itens = TFieldList("itens")
    itens.set_field_prefix("item")
    itens.add_field("", THidden("uniq"), {"uniqid": True})
    itens.add_field("Data", TDate("data"))
    itens.disable_post_empty_row()
    linhas = [{"item_uniq": "1", "item_data": ""}, {"item_uniq": "2", "item_data": "2026-01-02"}]
    with escopo_requisicao({"itens": linhas}):
        (linha,) = itens.get_post_data()
    assert (linha.uniq, linha.data) == ("2", "2026-01-02")
    itens.set_value([linha])
    assert props(itens)["rows"] == [{"item_uniq": "2", "item_data": "02/01/2026"}]
    itens.set_value([])
    itens.enable_empty_rows(2)
    assert len(props(itens)["rows"]) == 2 and len(props(itens)["rows"]) == 2


def test_comandos_da_lista(requisicao: Any) -> None:
    TFieldList.add_rows("itens", 2)
    TFieldList.clear_rows("itens", 1, form_name="f")
    TFieldList.send_data("f", "itens", {"a": [1, 2], "b": [3]})
    TFieldList.send_data("f", "itens", [StdClass(a=1), {"a": 2}])
    assert requisicao.comandos == [
        {"command": "field_list", "field": "itens", "op": "add_rows", "rows": 2},
        {"command": "field_list", "form": "f", "field": "itens", "op": "clear_rows", "start": 1},
        {"command": "send_data", "form": "f", "data": {"itens": [{"a": 1, "b": 3}, {"a": 2}]}},
        {"command": "send_data", "form": "f", "data": {"itens": [{"a": 1}, {"a": 2}]}},
    ]


# --- TModalForm --------------------------------------------------------------------------------------


def test_formulario_central() -> None:
    form = TModalForm("entrar")
    form.set_form_title("Entrar")
    login = TEntry("login")
    form.add_row_field(TLabel("Usuário"), login, True)
    form.add_row_content("Texto")
    form.add_action("Entrar", ver(), "fa:check")
    form.add_footer_action("Criar conta", ver())
    form.add_footer_action_link("Esqueci", ver(), None)
    p = props(form, "TModalForm")
    assert (p["name"], p["title"]) == ("entrar", "Entrar") and form.get_field("login") is login
    campo, conteudo = p["rows"]
    assert (campo["kind"], campo["label"], campo["floating"]) == ("field", "Usuário", True)
    assert campo["field"]["type"] == "TEntry"
    assert conteudo == {"kind": "content", "children": ["Texto"]}
    (entrar,) = p["actions"]
    assert entrar["props"]["action"] == {**VER, "post": True} and entrar["props"]["name"] == "btn_entrar"
    assert [no["type"] for no in p["footer_actions"]] == ["TButton", "TActionLink"]


# --- BootstrapFormBuilder ----------------------------------------------------------------------------


def test_construtor_linhas_abas_e_botoes() -> None:
    form = BootstrapFormBuilder("f")
    form.set_column_classes(2, ["col-sm-3", "col-sm-9"])
    form.set_tab_action(mudar())
    form.add_expand_button("Filtros")
    form.append_page("Dados")
    linha = form.add_fields([TLabel("Nome")], [TEntry("nome")])
    linha.id, linha.class_name, linha.hidden = "linha_nome", "destaque", True
    form.add_fields([THidden("id")])
    form.append_page("Outros")
    livre = form.add_content(["a"], ["b"])
    livre.layout = ["col-sm-6", "col-sm-6"]
    form.add_button("Copiar", "copiar", None)
    form.add_footer_widget("rodape")
    form.add_header_action("Topo", ver(), None)
    form.add_header_action_link("Link", ver(), None)
    p = props(form, "BootstrapFormBuilder")
    nome, escondida = p["pages"][0]["rows"]
    assert {k: nome[k] for k in ("id", "class", "hidden", "layout", "kind")} == {
        "id": "linha_nome",
        "class": "destaque",
        "hidden": True,
        "layout": ["col-sm-3", "col-sm-9"],
        "kind": "fields",
    }
    assert escondida["hidden"] is True and escondida["layout"] is None
    assert p["pages"][1] == {
        "title": "Outros",
        "rows": [{"kind": "content", "layout": ["col-sm-6", "col-sm-6"], "slots": [["a"], ["b"]]}],
    }
    assert p["tab_action"]["method"] == "on_mudar"
    assert p["expandable"] == {"label": "Filtros", "icon": "fa:search", "start_hidden": True}
    copiar, rodape = p["actions"]
    assert copiar["props"]["function"] == "copiar" and rodape == "rodape"
    topo, link = p["header_actions"]
    assert topo["props"]["action"]["post"] is True and link["props"]["action"] == {**VER, "post": False}
    with pytest.raises(NucleoError, match="add_fields"):
        form.add_fields(TEntry("solto"))  # type: ignore[arg-type]


def test_construtor_dentro_de_outro_passa_os_campos() -> None:
    fora, dentro = BootstrapFormBuilder("fora"), BootstrapFormBuilder("dentro")
    cep = TEntry("cep")
    dentro.add_fields([cep])
    fora.add_content([dentro])
    assert fora.get_field("cep") is cep and cep.get_form_name() == "fora"


def test_csrf() -> None:
    def montar() -> BootstrapFormBuilder:
        form = BootstrapFormBuilder("f")
        form.add_fields([TEntry("nome")])
        form.enable_csrf_protection()
        return form

    form = montar()
    escondido = props(form)["pages"][0]["rows"][0]
    assert escondido["hidden"] is True
    codigo = escondido["slots"][0][0]["props"]["value"]
    assert len(codigo) == 64
    from nucleo.core.contexto import com_params

    with com_params({"csrf_token": codigo, "nome": "a"}):
        montar().validate()
        assert dict(iter(form.get_data())) == {"nome": "a"}, "o código não chega ao programa"
    for errado in ({}, {"csrf_token": "x"}, {"csrf_token": ["x"]}):
        with com_params(errado), pytest.raises(NucleoError, match="CSRF"):
            montar().validate()


def test_mostrar_e_esconder_linha(requisicao: Any) -> None:
    BootstrapFormBuilder.hide_field("f", "a")
    BootstrapFormBuilder.show_field("f", "a")
    assert [c["state"] for c in requisicao.comandos] == ["hide", "show"]


# --- atalhos -----------------------------------------------------------------------------------------


def linhas_da_tabela(no: dict[str, Any]) -> list[dict[str, Any]]:
    return no["children"][0]["children"]


def test_formulario_rapido() -> None:
    form = TQuickForm("f")
    form.set_fields_by_row(2)
    form.set_form_title("Clientes")
    form.add_quick_field("Nome", TEntry("nome"), 300, TRequiredValidator())
    form.add_quick_field("Idade", TEntry("idade"))
    form.add_quick_fields("Período", [TDate("de"), TDate("ate")])
    form.add_quick_field("Id", THidden("id"))
    form.add_quick_action("Salvar", ver())
    form.add_quick_button("Copiar", "copiar")
    no = form.show()
    assert no is not None and (no["type"], no["props"]) == ("TForm", {"name": "f"})
    titulo, primeira, segunda, botoes = linhas_da_tabela(no)
    assert titulo["children"][0]["props"]["colspan"] == 4
    assert [c["children"][0]["type"] for c in primeira["children"]] == ["TLabel", "TEntry"] * 2
    rotulo = primeira["children"][0]["children"][0]["props"]
    assert (rotulo["for"], rotulo["color"]) == ("f_nome", "#FF0000")
    assert primeira["children"][1]["children"][0]["props"]["size"] == 300
    assert segunda["children"][1]["children"][0]["type"] == "THBox"
    assert [b["type"] for b in botoes["children"][0]["children"][0]["children"]] == ["TButton", "TButton"]
    assert no["children"][1]["type"] == "THidden", "campo escondido não ganha linha"
    assert set(form.get_fields()) == {"nome", "idade", "de", "ate", "id"}
    with pytest.raises(NucleoError):
        form.set_fields_by_row(4)


def test_wrapper_do_formulario_solta_os_botoes() -> None:
    form = BootstrapFormWrapper(TQuickForm("f"))
    form.add_quick_field("Nome", TEntry("nome"))
    salvar = form.add_quick_action("Salvar", ver())
    (botao,) = form.detach_action_buttons()
    assert botao is salvar and form.get_action_buttons() == []
    assert props(botao)["form"] == "f", "fora do formulário o botão ainda sabe de qual ele é"
    assert form.show()["type"] == "TForm"


def test_formulario_rapido_com_abas() -> None:
    form = TQuickNotebookForm("f")
    form.set_notebook_wrapper(BootstrapNotebookWrapper(TNotebook()))
    form.set_form_title("Clientes")
    form.append_page("Dados")
    form.add_quick_field("Nome", TEntry("nome"))
    form.append_page("Contato")
    form.add_quick_field("Fone", TEntry("fone"))
    form.add_quick_action("Salvar", ver())
    form.add_quick_action("Voltar", ver())
    no = form.show()
    assert no is not None and no["type"] == "TForm"
    titulo, abas, botoes = no["children"][0]["children"]
    assert [p["title"] for p in abas["props"]["pages"]] == ["Dados", "Contato"]
    assert len(titulo["children"]) == 1 and len(botoes["children"]) == 1
    assert all(len(p["children"][0]["children"]) == 1 for p in abas["props"]["pages"])


def test_datagrid_rapido() -> None:
    grade = TQuickGrid()
    grade.add_quick_column("Nome", "nome", "left", 200, ver(), ("order", "nome"))
    grade.add_quick_action("Ver", TDataGridAction([TelaPage, "on_ver"]), "id", "fa:eye")
    grade.add_item(StdClass(id=1, nome="a"))
    p = props(grade, "TDataGrid")
    assert p["columns"][0]["action"]["params"]["order"] == "nome" and p["columns"][0]["width"] == 200
    assert p["actions"] == [{"label": "Ver", "icon": "fa:eye"}]


def test_abas_em_botoes_e_do_lado() -> None:
    abas = BootstrapNotebookWrapper(TNotebook())
    abas.append_page("A", "a")
    assert set(props(abas, "TNotebook")) == {"pages"}
    abas.enable_pills()
    abas.set_tabs_direction("left", [3, 9])
    p = props(abas, "TNotebook")
    assert (p["pills"], p["direction"], p["divisions"]) == (True, "left", [3, 9])
    with pytest.raises(NucleoError):
        abas.set_tabs_direction("cima")


def test_botao_sem_formulario_nao_leva_nome() -> None:
    assert "form" not in props(TButton("b"))
