"""Peças da F4: cada teste confere o JSON da seção 16 do contrato."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest

from nucleo.control import TAction, TPage
from nucleo.core.adianti_application_config import AdiantiApplicationConfig
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.excecoes import NucleoError
from nucleo.core.json_contrato import para_json
from nucleo.database import TTransaction
from nucleo.util.std_class import StdClass
from nucleo.widget.base import TElement
from nucleo.widget.form import TEntry
from nucleo.widget.util import (
    TActionLink,
    TBarcodeDisplay,
    TBreadCrumb,
    TCalendar,
    TCardView,
    TDropDown,
    TExceptionView,
    TFullCalendar,
    TGantt,
    THyperLink,
    TIconView,
    TImage,
    TKanban,
    TMiniLoader,
    TPageStep,
    TPillBar,
    TProgressBar,
    TQRCodeDisplay,
    TSourceCode,
    TTextDisplay,
    TTimeline,
    TTreeView,
    TXMLBreadCrumb,
)
from tests.modelos import Cliente, criar_tabelas


class Tela(TPage):
    def on_ver(self, param: Any) -> None: ...

    def on_proibido(self, param: Any) -> None: ...

    @staticmethod
    def on_mover(param: Any) -> None: ...


@pytest.fixture(autouse=True)
def permissao() -> Iterator[None]:
    AdiantiCoreApplication.set_action_verification(lambda classe, metodo: metodo != "on_proibido")
    yield
    AdiantiCoreApplication.set_action_verification(None)


def acao(metodo: str = "on_ver", **params: Any) -> TAction:
    return TAction([Tela, metodo], params)


def pronta(metodo: str = "on_ver", post: bool = False, **params: Any) -> dict[str, Any]:
    fixa = metodo == "on_mover"
    return {"class": "Tela", "method": metodo, "params": params, "static": fixa, "post": post or fixa}


def props(peca: Any) -> dict[str, Any]:
    no = para_json(peca.show())
    assert no["type"] == type(peca).__name__
    return no.get("props", {})


def negrito(texto: str) -> dict[str, Any]:
    return {"type": "TElement", "props": {"tag": "b", "attributes": {}}, "children": [texto]}


# --- textos e links ----------------------------------------------------------------------------------


def test_text_display() -> None:
    texto = TTextDisplay(1840, "#2b6cd0", 14, "BU")
    texto.set_size(120)
    texto.set_text_align("right")
    texto.enable_toggle_visibility()
    texto.set_transformer(lambda valor: f"R$ {valor}")
    assert props(texto) == {
        "value": "R$ 1840",
        "color": "#2b6cd0",
        "size": 14,
        "decoration": "bu",
        "width": 120,
        "align": "right",
        "toggle_visibility": True,
    }
    assert props(TTextDisplay("a", "url(x)")) == {"value": "a"}


def test_text_display_so_aceita_estilo_do_contrato() -> None:
    texto = TTextDisplay("a")
    texto.set_style_property("font-size", "12px")
    texto.set_style_property("font-weight", "bold")
    assert props(texto) == {"value": "a", "size": "12px", "decoration": "b"}
    with pytest.raises(NucleoError):
        texto.set_style_property("background", "url(x)")


def test_action_link() -> None:
    link = TActionLink("Ver", acao(id=7), icon="fas:eye")
    link.add_style_class("btn")
    link.add_function("copiar")
    esperado = {
        "value": "Ver",
        "action": pronta(id=7),
        "icon": "fas:eye",
        "class": "btn",
        "function": "copiar",
    }
    assert props(link) == esperado
    link.set_action(acao("on_proibido"))
    assert props(link)["action"] == {"disabled": True}


def test_hyper_link(tmp_path: Path) -> None:
    link = THyperLink("Site", "https://exemplo.com.br", icon=TImage("fas:link"))
    assert props(link) == {"value": "Site", "href": "https://exemplo.com.br", "icon": "fas:link"}
    assert "href" not in props(THyperLink("x", "java\nscript:alert(1)"))
    AdiantiApplicationConfig.load(
        {"general": {"seed": "s" * 32}, "files": {"download_dirs": [str(tmp_path)]}}
    )
    arquivo = tmp_path / "nota.pdf"
    arquivo.write_text("x")
    assert props(THyperLink("x", arquivo))["href"].startswith("/engine/download?signed=")
    assert props(THyperLink("x", str(arquivo.name)))["href"] == "nota.pdf"


def test_image() -> None:
    assert props(TImage("fas:user #fff #2b6cd0")) == {"icon": "fas:user #fff #2b6cd0"}
    foto = TImage("/arquivo/1.png")
    foto.set_property("alt", "Foto")
    foto.set_property("width", 80)
    assert props(foto) == {"src": "/arquivo/1.png", "alt": "Foto", "width": 80}
    assert props(TImage("data:image/svg+xml;base64,AAAA")) == {}


def test_bread_crumb() -> None:
    caminho = TBreadCrumb.create(["Cadastros"])
    caminho.add_item("Clientes", action=acao())
    caminho.add_item("Joana", True, acao())
    caminho.select("Clientes")
    assert props(caminho) == {
        "items": [{"label": "Cadastros"}, {"label": "Clientes", "action": pronta()}, {"label": "Joana"}],
        "selected": "Clientes",
    }


def test_xml_bread_crumb(tmp_path: Path) -> None:
    menu = tmp_path / "menu.xml"
    menu.write_text(
        '<menu><menuitem label="Cadastros"><menu><menuitem label="Clientes">'
        "<action>ClienteList#method=on_reload</action>"
        "</menuitem></menu></menuitem></menu>",
        "utf-8",
    )
    caminho = TXMLBreadCrumb(str(menu), "ClienteList")
    assert props(caminho) == {"items": [{"label": "Cadastros"}, {"label": "Clientes"}]}
    with pytest.raises(NucleoError):
        TXMLBreadCrumb(str(menu), "Outra")


def test_page_step_e_pill_bar() -> None:
    itens = [{"label": "Dados", "action": pronta()}, {"label": "Pacote"}]
    for classe in (TPageStep, TPillBar):
        peca = classe()
        peca.add_item("Dados", acao())
        peca.add_item("Pacote")
        peca.select("Pacote")
        assert props(peca) == {"items": itens, "selected": "Pacote"}
    peca.select_index(0)  # type: ignore[attr-defined]
    assert props(peca) == {"items": itens, "selected_index": 0}


def test_progress_bar_e_mini_loader() -> None:
    barra = TProgressBar()
    barra.set_value(0)
    assert props(barra) == {"value": 0, "class": "info"}
    barra.set_value(68)
    barra.set_mask("{value} de 100")
    barra.set_class("success")
    barra.set_label("Meta")
    assert props(barra) == {"value": 68, "mask": "{value} de 100", "class": "success", "label": "Meta"}
    assert props(TMiniLoader("9", "gray")) == {"size": 9, "color": "gray"}


def test_drop_down() -> None:
    lista = TDropDown("Exportar", "fas:download", True, "Baixar")
    lista.set_button_class("btn")
    lista.set_button_size("lg")
    lista.add_header("Arquivo")
    lista.add_action("PDF", acao(tipo="pdf"), "far:file-pdf red", "Baixa em PDF")
    lista.add_post_action("Planilha", acao(), "form_busca")
    lista.add_separator()
    lista.add_action("Imprimir", "imprimir")
    lista.add_action_group("Mais", [["Copiar", acao(), "far:copy"]])
    solto = lista.add_action("Solto", acao(), add=False)
    assert solto not in lista.get_items()
    assert props(lista) == {
        "label": "Exportar",
        "icon": "fas:download",
        "caret": True,
        "title": "Baixar",
        "class": "btn btn-lg",
        "items": [
            {"kind": "header", "label": "Arquivo"},
            {
                "kind": "action",
                "label": "PDF",
                "icon": "far:file-pdf red",
                "title": "Baixa em PDF",
                "action": pronta(tipo="pdf"),
            },
            {"kind": "action", "label": "Planilha", "action": pronta(post=True)},
            {"kind": "separator"},
            {"kind": "action", "label": "Imprimir", "function": "imprimir"},
            {"kind": "header", "label": "Mais"},
            {"kind": "action", "label": "Copiar", "icon": "far:copy", "action": pronta()},
        ],
    }
    lista.clear_items()
    assert lista.get_items() == []


def test_exception_view() -> None:
    def cobrar(cartao: str) -> None:
        raise ValueError("falhou")

    try:
        cobrar("4111")
    except ValueError as erro:
        peca = TExceptionView(erro)
    chamadas = props(peca)["trace"]
    assert props(peca)["message"] == "ValueError: falhou"
    assert chamadas[0]["call"].endswith("cobrar") and chamadas[0]["file"].endswith("test_widget_util.py")
    assert set(chamadas[0]) == {"file", "line", "call"} and "4111" not in str(chamadas)
    AdiantiApplicationConfig.load({"general": {"debug": "0", "seed": "s" * 40}})
    assert "trace" not in props(peca) and "falhou" not in props(peca)["message"]


# --- códigos e calendário ----------------------------------------------------------------------------


def test_calendar(relogio: Any) -> None:
    calendario = TCalendar()
    assert props(calendario) == {"year": 2026, "month": 12, "width": 400, "height": 300}
    calendario.set_year("2027")
    calendario.set_month("02")
    calendario.set_size(330, 270)
    calendario.select_days([1, "15"])
    calendario.highlight_weekend()
    calendario.set_action(acao())
    assert props(calendario) == {
        "year": 2027,
        "month": 2,
        "selected_days": [1, 15],
        "highlight_weekend": True,
        "width": 330,
        "height": 270,
        "action": pronta(),
    }


def test_source_code(tmp_path: Path) -> None:
    codigo = TSourceCode()
    codigo.load_string("<?php\necho '<b>';")
    codigo.generate_row_numbers()
    assert props(codigo) == {"content": "<?php\necho '<b>';", "row_numbers": True}
    codigo.strip_tags()
    assert codigo.get_contents() == "echo '<b>';"
    (tmp_path / "a.py").write_bytes("# ação".encode("latin-1"))
    assert codigo.load_file(tmp_path / "a.py") and codigo.get_contents() == "# ação"
    assert codigo.load_file(tmp_path / "nao.py") is False


def test_source_code_com_as_cores_da_configuracao() -> None:
    config = {
        "general": {"debug": "1"},
        "highlight": {"keyword": "#62d3ea", "string": "", "number": "url(x)"},
    }
    AdiantiApplicationConfig.load(config)
    codigo = TSourceCode()
    codigo.load_string("x")
    assert props(codigo)["colors"] == {"keyword": "#62d3ea"}


def test_qr_code_e_codigo_de_barras() -> None:
    qr = TQRCodeDisplay("https://exemplo.com.br")
    qr.set_height(170)
    assert props(qr) == {"value": "https://exemplo.com.br", "height": 170}
    barras = TBarcodeDisplay(7891234567895)
    barras.set_type("ean13")
    assert props(barras) == {"value": "7891234567895", "height": 100, "barcode_type": "ean13"}
    with pytest.raises(NucleoError):
        barras.set_type("qr")


# --- listas ------------------------------------------------------------------------------------------


def test_timeline() -> None:
    linha = TTimeline()
    linha.set_time_display_mask("dd/mm/yyyy")
    linha.set_use_both_sides()
    linha.set_final_icon("fas:flag")
    ver = acao(id="{id}")
    ver.set_property("btn-class", "btn-primary")
    linha.add_action(ver, "Ver", "fas:eye", lambda objeto: objeto.valor)
    fatura = StdClass(valor="<i>10</i>")
    linha.add_item(
        1, "Fatura {id}", "Valor: <b>{valor}</b>", "2026-12-22 14:20:00", "fas:check", "right", fatura
    )
    linha.add_item(2, "Aviso", TElement.tag("b", "oi"), "2026-12-01", "fas:envelope")
    assert props(linha) == {
        "items": [
            {
                "id": 1,
                "label": "22/12/2026",
                "icon": "fas:check",
                "title": "Fatura 1",
                "time": "14:20",
                "actions": [
                    {"label": "Ver", "icon": "fas:eye", "class": "btn-primary", "action": pronta(id=1)}
                ],
                "align": "right",
                "children": ["Valor: ", negrito("<i>10</i>")],
            },
            {
                "id": 2,
                "label": "01/12/2026",
                "icon": "fas:envelope",
                "title": "Aviso",
                "align": "left",
                "children": [negrito("oi")],
            },
        ],
        "both_sides": True,
        "final_icon": "fas:flag",
    }


def test_tree_view() -> None:
    def mudar(item: StdClass) -> Any:
        return TElement.tag("b", item.label) if item.key == "n" else StdClass(dict(item), icon="fas:star")

    arvore = TTreeView()
    arvore.set_transformer(mudar)
    arvore.set_folder_transformer(lambda item: StdClass(dict(item), icon="fas:folder"))
    arvore.set_item_icon("far:file")
    arvore.set_item_action(acao())
    arvore.set_size(300)
    arvore.collapse()
    arvore.from_array(
        {"Contratos": {"c1": "Joana.pdf", "vazia": []}, "n": "Notas", "x": TElement.tag("b", "x")}
    )
    assert props(arvore) == {
        "items": [
            {
                "key": "Contratos",
                "label": "Contratos",
                "icon": "fas:folder",
                "items": [
                    {"key": "c1", "label": "Joana.pdf", "icon": "fas:star"},
                    {"key": "vazia", "label": "vazia", "icon": "fas:folder", "items": []},
                ],
            },
            {"children": [negrito("Notas")]},
            {"children": [negrito("x")]},
        ],
        "collapsed": True,
        "width": 300,
        "item_icon": "far:file",
        "item_action": pronta(),
    }


def test_card_view() -> None:
    cartoes = TCardView()
    cartoes.set_title_attribute("nome")
    cartoes.set_item_template("<b>{valor}</b> por mês")
    cartoes.set_color_attribute("cor")
    cartoes.set_item_width(270)
    cartoes.set_content_height(80)
    cartoes.set_item_class("pacote")
    cartoes.set_use_button()
    cartoes.enable_default_click(True, False)
    cartoes.enable_search(TEntry("busca"), "nome")
    cartoes.add_action(acao(id="{id}"), "Editar", "far:edit", title="Mudar o pacote")
    cartoes.add_action(acao("on_proibido"), "Excluir", "far:trash-can", lambda objeto: objeto.id != 1)
    cartoes.add_action_group("Mais", [["Copiar", acao(), "far:copy"]], "fas:bars")
    cartoes.add_item(StdClass(id=1, nome="Essencial", valor="R$ 59,90", cor="#6b737c"))
    cartoes.add_item(StdClass(id=2, nome="<b>x", valor="1", cor="url(x)"))
    esperado = {
        "items": [
            {
                "id": 1,
                "title": ["Essencial"],
                "children": [negrito("R$ 59,90"), " por mês"],
                "color": "#6b737c",
                "search_text": "Essencial",
                "actions": [pronta(id=1, key=1), None, pronta()],
            },
            {
                "id": 2,
                "title": ["<b>x"],
                "children": [negrito("1"), " por mês"],
                "search_text": "<b>x",
                "actions": [pronta(id=2, key=2), {"disabled": True}, pronta()],
            },
        ],
        "actions": [
            {"label": "Editar", "icon": "far:edit", "title": "Mudar o pacote"},
            {"label": "Excluir", "icon": "far:trash-can"},
            {"label": "Copiar", "icon": "far:copy"},
        ],
        "action_groups": [{"title": "Mais", "icon": "fas:bars", "actions": [2]}],
        "use_button": True,
        "default_click": {"head": True, "body": False},
        "search": "busca",
        "item_width": 270,
        "content_height": 80,
        "item_class": "pacote",
    }
    assert props(cartoes) == esperado
    cartoes.prepare_for_printing()
    impresso = props(cartoes)
    assert cartoes.is_printing() and "actions" not in impresso and "actions" not in impresso["items"][0]
    cartoes.clear()
    assert props(cartoes)["items"] == []


def test_modelo_em_arquivo_e_por_funcao(tmp_path: Path) -> None:
    arquivo = tmp_path / "cartao.html"
    arquivo.write_text(
        "<!--[main]--><b title='{nome}'>{nome}</b><a href='{url}'>x</a><!--[/main]-->", "utf-8"
    )
    cartoes = TCardView()
    cartoes.add_item(StdClass(id=1, nome='"><script>', url="javascript:x()"))
    cartoes.set_template_path(arquivo)
    titulo = {"tag": "b", "attributes": {"title": '"><script>'}}
    assert props(cartoes)["items"][0]["children"] == [
        {"type": "TElement", "props": titulo, "children": ['"><script>']},
        {"type": "TElement", "props": {"tag": "a", "attributes": {}}, "children": ["x"]},
    ]
    cartoes = TCardView()
    cartoes.add_item({"id": 1, "nome": "Joana"})
    cartoes.set_item_template_callback(lambda objeto: "<b>{nome}</b>")
    assert props(cartoes)["items"] == [{"id": 1, "children": [negrito("Joana")]}]


def test_itens_do_banco_abrem_a_transacao(banco: dict[str, Any]) -> None:
    with TTransaction.open("teste") as conn:
        criar_tabelas(conn)
        cliente = Cliente.create({"nome": "Joana"})
    cartoes = TCardView()
    cartoes.set_item_database("teste")
    cartoes.set_title_attribute("nome")
    cartoes.set_item_template_callback(lambda objeto: str(TTransaction.get_database()))
    cartoes.add_item(cliente)
    assert props(cartoes)["items"] == [{"id": cliente.id, "title": ["Joana"], "children": ["teste"]}]
    assert TTransaction.get() is None


def test_icon_view() -> None:
    icones = TIconView()
    icones.set_icon_attribute("icone")
    icones.set_label_attribute("nome")
    icones.set_info_attributes(["id", "tipo"])
    icones.enable_double_click()
    icones.enable_popover("{nome}", "Enviado em\n{dia}", "top", lambda objeto: objeto.dia)
    icones.enable_move_action(acao("on_mover"), {"tipo": "arquivo"}, {"tipo": "pasta"})
    icones.add_context_menu_option("Abrir", acao(nome="{nome}"), "fas:eye")
    icones.add_context_menu_option(None)
    icones.add_context_menu_option("Mais")
    icones.add_context_menu_option("Excluir", acao(), None, lambda objeto: objeto.tipo == "arquivo")
    icones.add_item(StdClass(id=1, tipo="pasta", nome="Notas", icone="fas:folder", segredo="x")).id = "p1"
    icones.add_item(StdClass(id=2, tipo="arquivo", nome="a.pdf", icone="far:file", dia="22/12"))
    quebra = {"type": "TElement", "props": {"tag": "br", "attributes": {}}}
    comum = [{"kind": "separator"}, {"kind": "header", "label": "Mais"}]
    assert props(icones) == {
        "items": [
            {
                "id": "p1",
                "info": {"id": 1, "tipo": "pasta"},
                "menu": [
                    {
                        "kind": "action",
                        "label": "Abrir",
                        "icon": "fas:eye",
                        "action": pronta(nome="Notas", id=1, tipo="pasta"),
                    },
                    *comum,
                ],
                "icon": "fas:folder",
                "label": "Notas",
                "drop": True,
            },
            {
                "id": 2,
                "info": {"id": 2, "tipo": "arquivo"},
                "menu": [
                    {
                        "kind": "action",
                        "label": "Abrir",
                        "icon": "fas:eye",
                        "action": pronta(nome="a.pdf", id=2, tipo="arquivo"),
                    },
                    *comum,
                    {"kind": "action", "label": "Excluir", "action": pronta(id=2, tipo="arquivo")},
                ],
                "icon": "far:file",
                "label": "a.pdf",
                "popover": {"title": "a.pdf", "content": ["Enviado em", quebra, "22/12"], "side": "top"},
                "drag": True,
            },
        ],
        "double_click": True,
        "move_action": pronta("on_mover"),
    }


@pytest.mark.parametrize(
    ("seletor", "arrasta"),
    [
        ({"tipo": "!pasta"}, True),
        ({"tipo": ["foto", "arquivo"]}, True),
        ({"tipo": "foto"}, False),
        ({}, True),
    ],
)
def test_icon_view_seletor(seletor: dict[str, Any], arrasta: bool) -> None:
    icones = TIconView()
    icones.enable_move_action(acao("on_mover"), seletor, {"tipo": "pasta"})
    icones.set_info_attributes(["tipo"])
    icones.set_item_template("<b>{tipo}</b>")
    icones.add_item(StdClass(id=1, tipo="arquivo"))
    item = props(icones)["items"][0]
    assert item.get("drag", False) is arrasta and "drop" not in item
    assert item["children"] == [negrito("arquivo")]


# --- quadro, agenda e Gantt --------------------------------------------------------------------------


def test_kanban() -> None:
    quadro = TKanban()
    quadro.add_stage(1, "Contato", color="#eee")
    quadro.add_stage("2", "Fechado")
    quadro.add_item(10, 1, "Joana", "Quer <b>visita</b>", "#2b6cd0")
    quadro.add_item(11, "1", "{nome}", "{nome}", None, StdClass(nome="<b>Pedro</b>"))
    quadro.add_item_action("Editar", acao(), "far:edit", use_button=True).button_class = "btn-primary"
    quadro.add_item_action("Excluir", acao(), "far:trash-can", lambda objeto: objeto.id == 10)
    quadro.add_stage_action("Renomear", acao(nome="{title}"), "fas:pen", lambda etapa: etapa.id == 1)
    quadro.add_stage_shortcut("Novo", acao(), "fas:plus")
    quadro.set_item_drop_action(acao("on_mover"))
    quadro.set_stage_drop_action(acao("on_mover"))
    quadro.set_stage_height("500px")
    quadro.enable_top_scrollbar()

    def atalho(etapa: Any) -> dict[str, Any]:
        return {"label": "Novo", "icon": "fas:plus", "action": pronta(id=etapa, key=etapa)}

    assert props(quadro) == {
        "stages": [
            {
                "id": 1,
                "title": "Contato",
                "color": "#eee",
                "actions": [
                    {"label": "Renomear", "icon": "fas:pen", "action": pronta(nome="Contato", id=1, key=1)}
                ],
                "shortcuts": [atalho(1)],
                "items": [
                    {
                        "id": 10,
                        "title": "Joana",
                        "color": "#2b6cd0",
                        "children": ["Quer ", negrito("visita")],
                        "actions": [pronta(id=10, key=10), pronta(id=10, key=10)],
                    },
                    {
                        "id": 11,
                        "title": "<b>Pedro</b>",
                        "children": ["<b>Pedro</b>"],
                        "actions": [pronta(id=11, key=11), None],
                    },
                ],
            },
            {"id": "2", "title": "Fechado", "shortcuts": [atalho("2")], "items": []},
        ],
        "item_actions": [
            {"label": "Editar", "icon": "far:edit", "use_button": True, "class": "btn-primary"},
            {"label": "Excluir", "icon": "far:trash-can"},
        ],
        "item_drop_action": pronta("on_mover"),
        "stage_drop_action": pronta("on_mover"),
        "stage_height": "500px",
        "top_scrollbar": True,
    }


def test_kanban_regras() -> None:
    quadro = TKanban()
    with pytest.raises(NucleoError):
        quadro.set_item_drop_action(acao())
    quadro.enable_drag_scroll()
    with pytest.raises(NucleoError):
        quadro.set_stage_drop_action(acao("on_mover"))
    quadro.set_metadata("stage_field", "etapa")
    quadro.set_metadata("color_field", "cor")
    quadro.add_stage(3, "Visita")
    quadro.add_object(StdClass(id=9, etapa=3, cor="red"))
    assert props(quadro)["stages"][0]["items"] == [{"id": 9, "color": "red"}]
    quadro.clear()
    assert props(quadro)["stages"][0]["items"] == []


def test_full_calendar(relogio: Any) -> None:
    agenda = TFullCalendar(default_view="listWeeky")
    agenda.set_time_range("07:00:00", "20:00:00")
    agenda.enable_days([1, 2, 3])
    agenda.set_height(600)
    agenda.disable_weekend()
    agenda.disable_resizing()
    agenda.enable_popover("{nome}", "Sala <b>{sala}</b>")
    agenda.set_event_click_action(acao())
    agenda.set_day_click_action(acao())
    agenda.set_event_update_action(acao("on_mover"))
    visita = StdClass(nome="Entrevista", sala=2)
    agenda.add_event(
        1, "Entrevista", "2026-12-22 14:30", datetime(2026, 12, 22, 15, 30), "/visita", "#fff", visita
    )
    agenda.add_event(2, TFullCalendar.render_popover("Recesso", "Aviso", "Fechado"), "2026-12-24")
    assert props(agenda) == {
        "current_date": "2026-12-22",
        "default_view": "listWeek",
        "min_time": "07:00:00",
        "max_time": "20:00:00",
        "enabled_days": [1, 2, 3],
        "height": 600,
        "business_days": [1, 2, 3, 4, 5],
        "movable": True,
        "resizable": False,
        "events": [
            {
                "id": 1,
                "title": "Entrevista",
                "popover": {"title": "Entrevista", "content": ["Sala ", negrito("2")]},
                "start": "2026-12-22T14:30:00",
                "end": "2026-12-22T15:30:00",
                "url": "/visita",
                "color": "#fff",
            },
            {
                "id": 2,
                "title": "Recesso",
                "popover": {"title": "Aviso", "content": ["Fechado"]},
                "start": "2026-12-24",
            },
        ],
        "event_click_action": pronta(),
        "day_click_action": pronta(),
        "event_update_action": pronta("on_mover"),
    }
    agenda.set_reload_action(acao())
    assert "events" not in props(agenda) and props(agenda)["reload_action"] == pronta()


def test_full_calendar_recusa_o_que_nao_existe() -> None:
    agenda = TFullCalendar()
    with pytest.raises(NucleoError):
        agenda.set_option("eventContent", "function() {}")
    with pytest.raises(NucleoError):
        agenda.add_event(1, "x", "ontem")
    inicio, fim = TFullCalendar.get_interval({"start": "2026-12-01", "end": "2027-01-05T00:00:00"})
    assert (fim - inicio).days == 35
    ruins = ({}, {"start": "2026-12-01", "end": "2026-12-01"}, {"start": "2026-01-01", "end": "2027-02-01"})
    for ruim in ruins:
        with pytest.raises(NucleoError):
            TFullCalendar.get_interval(ruim)


def test_gantt(relogio: Any) -> None:
    gantt = TGantt(TGantt.MODE_DAYS, "sm")
    gantt.set_title("Salas")
    gantt.set_start_date("2026-12-21")
    gantt.add_row(1, "Sala 1")
    gantt.add_event(7, 1, "Pintura", "2026-12-22 00:00:00", "2026-12-27 00:00:00", "#1d7f50", 60)
    gantt.enable_striped_rows()
    gantt.enable_full_hours()
    gantt.set_reload_action(acao())
    gantt.set_day_click_action(acao())
    gantt.set_event_click_action(acao())
    gantt.enable_drag_event(acao("on_mover"), 60)
    gantt.set_transformer_event_label(
        lambda evento, eventos, periodo: f"{evento.title} {len(eventos)} {periodo[0]}"
    )
    gantt.set_transformer_time_title(lambda inicio, fim, eventos: f"{inicio} a {fim}")
    modos = {"view_mode": "MODE_DAYS", "size_mode": "sm"}
    clique = {**pronta(**modos), "register_state": False}
    assert props(gantt) == {
        "title": "Salas",
        "time_title": "2026-12-21 a 2027-01-04",
        "view_mode": "MODE_DAYS",
        "size": "sm",
        "start_date": "2026-12-21",
        "end_date": "2027-01-04",
        "rows": [{"id": 1, "title": "Sala 1"}],
        "events": [
            {
                "id": 7,
                "row_id": 1,
                "title": "Pintura 1 2026-12-21",
                "start_time": "2026-12-22T00:00:00",
                "end_time": "2026-12-27T00:00:00",
                "color": "#1d7f50",
                "percent": 60,
            }
        ],
        "navigation": {
            "previous": pronta(start_time="2026-12-06", end_time="2026-12-20"),
            "today": pronta(start_time="2026-12-22", end_time="2027-01-06"),
            "next": pronta(start_time="2027-01-05", end_time="2027-01-31"),
        },
        "striped_rows": True,
        "full_hours": True,
        "day_click_action": clique,
        "event_click_action": clique,
        "event_update_action": pronta("on_mover", **modos),
        "minutes_step": 60,
    }


def test_gantt_por_mes_cabecalho_e_objeto(relogio: Any) -> None:
    gantt = TGantt(TGantt.MODE_MONTHS)
    assert (gantt.get_start_date(), gantt.get_end_date()) == ("2026-12-01", "2027-02-28")
    for nome, campo in {"group": "sala", "title": "[visita->nome]", "start": "ini", "end": "fim"}.items():
        gantt.set_metadata(f"{nome}_field", campo)
    gantt.set_metadata("attributes", {"popover": "Com {nome}"})
    gantt.add_object(StdClass(id=5, sala=2, nome="Entrevista", ini="2026-12-01", fim="2026-12-02"))
    gantt.set_reload_action(acao())
    gantt.enable_size_mode_button(with_icon=False)
    gantt.add_header_action(acao(), "Novo", "fas:plus")
    saida = props(gantt)
    assert saida["events"] == [
        {
            "id": 5,
            "row_id": 2,
            "title": "Entrevista",
            "popover": {"content": ["Com Entrevista"]},
            "start_time": "2026-12-01",
            "end_time": "2026-12-02",
        }
    ]
    novo, zoom = saida["header"]
    assert (novo["type"], novo["props"]["value"], novo["props"]["class"]) == ("TActionLink", "Novo", "btn")
    assert novo["props"]["action"]["params"]["event_ids"] == [5]
    assert (zoom["type"], len(zoom["props"]["items"])) == ("TDropDown", 4)
    medio = zoom["props"]["items"][1]
    assert (medio["icon"], medio["action"]["params"]) == ("fas:circle", {"size_mode": "md"})
    gantt.clear_events()
    assert props(gantt)["events"] == []
    for ruim in (lambda: gantt.set_size_mode("xl"), lambda: gantt.set_interval("sempre")):
        with pytest.raises(NucleoError):
            ruim()
