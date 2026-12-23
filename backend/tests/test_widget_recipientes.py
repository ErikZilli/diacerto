"""JSON de recipientes, diálogos e menu, conforme docs/framework/contrato-json.md."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from nucleo.control import TAction, TPage
from nucleo.core import AdiantiApplicationConfig, AdiantiApplicationLoader
from nucleo.core.contexto import escopo_requisicao
from nucleo.core.excecoes import NucleoError
from nucleo.widget.base import TElement, TScript, TStyle
from nucleo.widget.container import (
    TAccordion,
    TExpander,
    TFrame,
    THBox,
    TJQueryDialog,
    TNotebook,
    TPageFrame,
    TPageWrapper,
    TPanel,
    TPanelGroup,
    TScroll,
    TTable,
    TTableRow,
    TVBox,
)
from nucleo.widget.dialog import TAlert, TInputDialog
from nucleo.widget.form import TButton, TEntry, TForm, TLabel
from nucleo.widget.menu import TMenu, TMenuBar, TMenuItem, TMenuParser
from nucleo.wrapper import BootstrapFormBuilder


class TelaPage(TPage):
    def on_ver(self, param: Any) -> None: ...

    @staticmethod
    def on_mudar(param: Any) -> None: ...


VER = {"class": "TelaPage", "method": "on_ver", "params": {}, "static": False, "post": False}
MUDAR = {"class": "TelaPage", "method": "on_mudar", "params": {}, "static": True, "post": False}


@pytest.fixture(autouse=True)
def tela(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(AdiantiApplicationLoader._carregadas, "TelaPage", TelaPage)
    AdiantiApplicationConfig.load(
        {"general": {"application": "teste", "debug": "1"}, "permission": {"public_classes": ["TelaPage"]}}
    )


# --- base --------------------------------------------------------------------------------------------


def test_elemento_antes_depois_e_busca() -> None:
    pai, filho = TElement("div"), TElement.tag("b", "x", {"class": "forte"})
    filho.before("antes")
    filho.after(TElement.tag("i", "depois"))
    pai.add(filho)
    no: Any = pai.show()
    assert [n if isinstance(n, str) else n["props"]["tag"] for n in no["children"]] == ["antes", "b", "i"]
    avo = TElement.tag("div", [pai, TElement("b")])
    assert avo.find("b", {"class": "forte"}) == [filho] and len(avo.find("b")) == 2
    assert filho.get_contents() == (
        '{"type": "TElement", "props": {"tag": "b", "attributes": {"class": "forte"}}, "children": ["x"]}'
    )


def test_script_so_aceita_nome_de_funcao(requisicao: Any) -> None:
    TScript.create("set_page_title", "Clientes")
    assert requisicao.comandos == [{"command": "script", "function": "set_page_title", "args": ["Clientes"]}]
    with pytest.raises(NucleoError):
        TScript.create("alert('x')")


def test_estilo() -> None:
    estilo: Any = TStyle("caixa")
    assert not estilo.has_content()
    estilo.background_color = "red"
    assert estilo.background_color == "red" and estilo.get_inline() == "background-color: red;"
    assert estilo.get_contents() == "<style>\n.caixa {\n  background-color: red;\n}\n</style>\n"


# --- recipientes -------------------------------------------------------------------------------------


def test_caixas() -> None:
    assert TVBox.pack("a", None, "b").show() == {"type": "TVBox", "children": ["a", "b"]}
    assert THBox.pack(TVBox.pack("a")).show() == {
        "type": "THBox",
        "children": [{"type": "TVBox", "children": ["a"]}],
    }


def test_expander() -> None:
    expander = TExpander("Filtros")
    expander.set_button_property("class", "btn-primary")
    expander.set_caret_side("right")
    expander.set_pull_side("left")
    expander.add("dentro")
    assert expander.show() == {
        "type": "TExpander",
        "props": {"label": "Filtros", "class": "btn-primary", "caret_side": "right", "pull_side": "left"},
        "children": ["dentro"],
    }


def test_sanfona_guarda_os_paineis_na_ordem_e_aceita_titulo_repetido() -> None:
    assert TAccordion().show() == {"type": "TAccordion", "props": {"pages": []}}
    sanfona = TAccordion()
    sanfona.set_property("id", "duvidas")
    sanfona.append_page("Prazo", "Três dias")
    sanfona.append_page("Prazo", TLabel("<b>Depende</b>"))
    no = sanfona.show()
    assert no is not None and (no["type"], no["id"]) == ("TAccordion", "duvidas")
    primeira, segunda = no["props"]["pages"]
    assert primeira == {"title": "Prazo", "children": ["Três dias"]}
    assert segunda["title"] == "Prazo"
    assert segunda["children"][0]["props"]["value"] == "<b>Depende</b>"


def test_frame_scroll_e_painel_fixo() -> None:
    frame = TFrame(300, "50%")
    frame.set_legend("Endereço")
    assert frame.show() == {
        "type": "TFrame",
        "props": {"legend": "Endereço", "width": 300, "height": "50%"},
    }
    rolagem = TScroll()
    rolagem.set_size("100%", 200)
    rolagem.set_transparency(True)
    rolagem.add("x")
    assert rolagem.show() == {
        "type": "TScroll",
        "props": {"width": "100%", "height": 200, "margin": 2, "transparent": True},
        "children": ["x"],
    }
    painel = TPanel(400, 300)
    painel.put("x", 10, 20)
    assert painel.show() == {
        "type": "TPanel",
        "props": {"width": 400, "height": 300, "items": [{"col": 10, "row": 20, "children": ["x"]}]},
    }


def test_abas() -> None:
    abas = TNotebook()
    abas.append_page("Dados", "um")
    abas.append_page("Notas", TVBox.pack("dois"))
    abas.set_current_page(1)
    abas.set_tabs_sensibility(False)
    abas.set_tab_action(TAction(["TelaPage", "on_mudar"]))
    assert abas.get_page_count() == 2
    assert abas.show() == {
        "type": "TNotebook",
        "props": {
            "pages": [
                {"title": "Dados", "children": ["um"]},
                {"title": "Notas", "children": [{"type": "TVBox", "children": ["dois"]}]},
            ],
            "current_page": 1,
            "tabs_sensitive": False,
            "tab_action": MUDAR,
        },
    }


@pytest.mark.parametrize("classe", [TPageFrame, TPageWrapper])
def test_pagina_dentro_da_pagina(classe: Any) -> None:
    quadro = classe()
    quadro.set_class(TelaPage)
    quadro.set_method("on_ver")
    with escopo_requisicao({"id": 7}):
        quadro.preserve_request_parameters(["id", "nada"])
    assert quadro.show() == {
        "type": "TPageFrame",
        "props": {
            "class": "TelaPage",
            "method": "on_ver",
            "params": {"id": 7},
            "width": "100%",
            "height": 400,
        },
    }


def test_painel_com_cabecalho_e_rodape() -> None:
    painel = TPanelGroup("Clientes")
    painel.collapse()
    painel.add_header_action_link(TLabel("Novo"), TAction(["TelaPage", "on_ver"]), "fa:plus")
    painel.get_body().add("corpo")
    painel.add_footer("rodapé")
    assert painel.show() == {
        "type": "TPanelGroup",
        "props": {
            "title": "Clientes",
            "header_actions": [
                {
                    "type": "TButton",
                    "props": {"name": "btn_on_ver_0", "label": "Novo", "icon": "fa:plus", "action": VER},
                }
            ],
            "footer": ["rodapé"],
            "collapsible": True,
            "collapsed": True,
        },
        "children": ["corpo"],
    }


def test_tabela() -> None:
    tabela = TTable.create({"width": "100%", "class": "table"})
    tabela.add_section("thead")
    tabela.add_row_set("Nome")
    tabela.add_section("tbody")
    linha = tabela.add_row()
    linha.set_property("class", "destaque")
    linha.add_cell("Ana").set_property("colspan", 2)
    tabela.add_row_set(["a", "b"])
    no: Any = tabela.show()
    assert no["props"] == {"width": "100%", "class": "table"}
    assert no["children"][0] == {
        "type": "TTableRow",
        "props": {"section": "thead"},
        "children": [{"type": "TTableCell", "props": {"tag": "th"}, "children": ["Nome"]}],
    }
    assert no["children"][1] == {
        "type": "TTableRow",
        "props": {"section": "tbody", "class": "destaque"},
        "children": [{"type": "TTableCell", "props": {"tag": "td", "colspan": 2}, "children": ["Ana"]}],
    }
    assert no["children"][2]["children"][0]["children"] == [{"type": "THBox", "children": ["a", "b"]}]
    with pytest.raises(NucleoError):
        TTableRow().add_cell(None)
    with pytest.raises(NucleoError):
        tabela.add_section("x")


def test_tabela_de_dados() -> None:
    no: Any = TTable.from_data([{"a": 1, "b": None}, {"a": 2}], None, {"align": "left"}).show()
    assert [linha["props"].get("class") for linha in no["children"]] == [None, "odd", "even"]
    assert no["children"][0]["children"][0]["props"] == {"tag": "th", "align": "left"}
    assert [[c["children"] for c in linha["children"]] for linha in no["children"][1:]] == [
        [["1"], [""]],
        [["2"], [""]],
    ]
    assert TTable.from_data([]).show() is not None


# --- janelas e avisos --------------------------------------------------------------------------------


def test_dialogo_abre_e_fecha(requisicao: Any) -> None:
    dialogo = TJQueryDialog()
    dialogo.set_id("ajuda")
    dialogo.set_title("Ajuda")
    dialogo.set_size(400, None)
    dialogo.add("texto")
    dialogo.add_action("Ver", TAction(["TelaPage", "on_ver"]))
    dialogo.set_close_action(TAction(["TelaPage", "on_mudar"]))
    assert dialogo.show() is None
    dialogo.close()
    TJQueryDialog.close_latest()
    abrir, fechar, fechar_ultima = requisicao.comandos
    pagina = abrir["page"]
    assert abrir["command"] == "open_window"
    assert (pagina["class"], pagina["title"], pagina["target"]) == ("ajuda", "Ajuda", "window")
    assert pagina["window"] == {"width": 400, "close_action": MUDAR}
    texto, ver, ok = pagina["tree"]["children"]
    assert texto == "texto" and ver["props"]["action"] == {**VER, "post": True}
    assert ver["props"]["close_window"] and ok["props"] == {
        "name": "btn_ajuda_ok",
        "label": "OK",
        "close_window": True,
    }
    assert fechar == {"command": "close_window", "class": "ajuda"}
    assert fechar_ultima == {"command": "close_window"}
    with pytest.raises(NucleoError, match="on_ver"):
        dialogo.set_close_action(TAction(["TelaPage", "on_ver"]))


def test_formulario_em_janela(requisicao: Any) -> None:
    form = BootstrapFormBuilder("f")
    form.add_fields([TEntry("nome")])
    form.add_action("Salvar", TAction(["TelaPage", "on_ver"]))
    form.add_action("Aplicar", TAction(["TelaPage", "on_ver"], {"stay-open": 1}))
    TInputDialog("Novo", form)
    simples = TForm("s")
    simples.add(TEntry("x"))
    TInputDialog("", simples, TAction(["TelaPage", "on_mudar"]), "Enviar")
    um, dois = (comando["page"] for comando in requisicao.comandos)
    assert (um["class"], um["title"], um["target"]) == ("TInputDialog", "Novo", "window")
    botoes = um["tree"]["children"][0]["props"]["actions"]
    assert [b["props"].get("close_window") for b in botoes] == [True, None]
    form_simples = dois["tree"]["children"][0]
    assert form_simples["type"] == "TForm"
    assert form_simples["children"][1]["props"] == {
        "name": "btn_s",
        "form": "s",
        "label": "Enviar",
        "action": {**MUDAR, "post": True},
        "close_window": True,
    }
    with pytest.raises(NucleoError):
        TInputDialog("", TForm("z"))


def test_aviso_na_pagina() -> None:
    assert TAlert("error", "Falhou", False).show() == {
        "type": "TAlert",
        "props": {"kind": "danger", "closable": False},
        "children": ["Falhou"],
    }


def test_botao_sem_janela_nao_muda() -> None:
    assert TButton("b").show() == {"type": "TButton", "props": {"name": "b"}}


# --- menu --------------------------------------------------------------------------------------------

XML = """<?xml version="1.0" encoding="ISO-8859-1"?>
<menu>
  <menuitem label="Cadastros">
    <icon>fas:folder</icon>
    <menu>
      <menuitem label="_t{Users}">
        <icon>fas:user</icon><action>UserList#method=on_ver&amp;id=1</action></menuitem>
      <menuitem label="Relatórios">
        <menu><menuitem label="Vendas"><action>VendaReport</action></menuitem></menu>
      </menuitem>
      <menuitem label="Vazio"><menu></menu></menuitem>
    </menu>
  </menuitem>
  <menuitem label="Site"><action>https://exemplo.com.br</action></menuitem>
  <menuitem label="Manual"><action>\\ajuda/manual</action></menuitem>
</menu>"""


@pytest.fixture
def menu_xml(tmp_path: Path) -> Path:
    arquivo = tmp_path / "menu.xml"
    arquivo.write_text(XML, "iso-8859-1")
    return arquivo


def test_barra_lida_do_xml(menu_xml: Path) -> None:
    barra = TMenuBar.new_from_xml(menu_xml)
    assert barra.show() == {
        "type": "TMenuBar",
        "props": {
            "items": [
                {
                    "type": "TMenuItem",
                    "props": {
                        "label": "Cadastros",
                        "icon": "fas:folder",
                        "items": [
                            {
                                "type": "TMenuItem",
                                "props": {
                                    "label": "Users",
                                    "icon": "fas:user",
                                    "action": {
                                        "class": "UserList",
                                        "method": "on_ver",
                                        "params": {"id": "1"},
                                    },
                                },
                            },
                            {
                                "type": "TMenuItem",
                                "props": {
                                    "label": "Relatórios",
                                    "items": [
                                        {
                                            "type": "TMenuItem",
                                            "props": {"label": "Vendas", "action": {"class": "VendaReport"}},
                                        }
                                    ],
                                },
                            },
                        ],
                    },
                },
                {"type": "TMenuItem", "props": {"label": "Site", "url": "https://exemplo.com.br"}},
                {"type": "TMenuItem", "props": {"label": "Manual", "url": "ajuda/manual"}},
            ]
        },
    }


def test_menu_esconde_o_que_a_pessoa_nao_pode(menu_xml: Path) -> None:
    barra = TMenuBar.new_from_xml(menu_xml, lambda classe: classe == "UserList")
    cadastros, site = barra.get_menu_items()
    submenu = cadastros.get_menu()
    assert submenu is not None and [i.get_label() for i in submenu.get_menu_items()] == ["_t{Users}"]
    assert site.get_label() == "Site"


def test_menu_montado_em_python() -> None:
    menu = TMenu(item_transformer=lambda item: item.set_right_widget(TElement.tag("b", "3")))
    menu.add_menu_item(TMenuItem("Ver", TAction(["TelaPage", "on_ver"]), "fa:eye"))
    assert menu.show() == {
        "type": "TMenu",
        "props": {
            "items": [
                {
                    "type": "TMenuItem",
                    "props": {
                        "label": "Ver",
                        "icon": "fa:eye",
                        "action": VER,
                        "right": {
                            "type": "TElement",
                            "props": {"tag": "b", "attributes": {}},
                            "children": ["3"],
                        },
                    },
                }
            ]
        },
    }


def test_consulta_ao_menu(menu_xml: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    class ApplicationTranslator:
        @staticmethod
        def translate(palavra: str) -> str:
            return {"Users": "Usuários"}[palavra]

    monkeypatch.setitem(AdiantiApplicationLoader._carregadas, "ApplicationTranslator", ApplicationTranslator)
    menu = TMenuParser(menu_xml)
    assert menu.get_path("UserList") == ["Cadastros", "Usuários"]
    assert menu.get_path("VendaReport") == ["Cadastros", "Relatórios", "Vendas"]
    assert menu.get_path("Nada") is None
    assert menu.get_indexed_programs()["VendaReport"] == "Relatórios > Vendas"
    assert menu.module_exists("Relatórios") and not menu.module_exists("Site")
    assert list(menu.get_modules()) == ["Cadastros", "Relatórios", "Vazio"]


@pytest.mark.parametrize(
    "conteudo", ["<menu>", '<!DOCTYPE menu [<!ENTITY a "b">]><menu><menuitem label="&a;"/></menu>']
)
def test_menu_invalido_ou_com_entidade_e_recusado(tmp_path: Path, conteudo: str) -> None:
    arquivo = tmp_path / "menu.xml"
    arquivo.write_text(conteudo, "utf-8")
    with pytest.raises(NucleoError):
        TMenuParser(arquivo)
    with pytest.raises(NucleoError):
        TMenuParser(tmp_path / "nada.xml")
