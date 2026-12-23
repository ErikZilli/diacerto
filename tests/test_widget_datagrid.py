"""JSON do datagrid, conforme a seção 12 de docs/framework/contrato-json.md."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from nucleo.base.adianti_standard_list_export_trait import AdiantiStandardListExportTrait
from nucleo.control import TPage
from nucleo.core import AdiantiApplicationConfig, AdiantiApplicationLoader
from nucleo.core.contexto import escopo_requisicao
from nucleo.core.excecoes import NucleoError
from nucleo.util.std_class import StdClass
from nucleo.widget.datagrid import (
    TDataGrid,
    TDataGridAction,
    TDataGridActionGroup,
    TDataGridColumn,
    TPageNavigation,
)
from nucleo.widget.form import TCheckList, TEntry


class TelaPage(TPage):
    def on_ver(self, param: Any) -> None: ...

    @staticmethod
    def on_marcar(param: Any) -> None: ...


class ProibidaPage(TPage):
    def on_ver(self, param: Any) -> None: ...


@pytest.fixture(autouse=True)
def tela(monkeypatch: pytest.MonkeyPatch) -> None:
    for pagina in (TelaPage, ProibidaPage):
        monkeypatch.setitem(AdiantiApplicationLoader._carregadas, pagina.__name__, pagina)
    AdiantiApplicationConfig.load(
        {
            "general": {"application": "teste", "debug": "1", "seed": "x" * 40},
            "permission": {"public_classes": ["TelaPage"]},
        }
    )


def props(no: Any) -> dict[str, Any]:
    desenho = no.show()
    assert desenho is not None
    return desenho["props"]


def acao(rotulo: str = "Ver", pagina: Any = TelaPage) -> TDataGridAction:
    nova = TDataGridAction([pagina, "on_ver"])
    nova.set_field("id")
    nova.set_label(rotulo)
    return nova


def vendas(**opcoes: Any) -> TDataGrid:
    """Estado, cidade, cliente e valor com soma."""
    grade = TDataGrid()
    grade.add_column(TDataGridColumn("cliente", "Cliente"))
    valor = grade.add_column(TDataGridColumn("valor", "Valor", "right"))
    valor.enable_total("sum", "R$ ", 2, ",", ".")
    grade.add_group("uf", "Estado: ", **opcoes)
    return grade


ITENS = [
    {"uf": "SC", "cidade": "Içara", "cliente": "Ana", "valor": 1000},
    {"uf": "SC", "cidade": "Criciúma", "cliente": "Bia", "valor": "234.5"},
    {"uf": "RS", "cidade": "Torres", "cliente": "Caio", "valor": None},
]


def itens() -> list[StdClass]:
    return [StdClass(**item) for item in ITENS]


def test_grupo_com_subtotal_e_total_no_rodape() -> None:
    grade = vendas()
    grade.add_items(itens())
    p = props(grade)
    assert p["rows"] == [
        {"kind": "group", "level": 0, "label": "Estado: SC"},
        {"cells": {"cliente": "Ana", "valor": 1000}},
        {"cells": {"cliente": "Bia", "valor": "234.5"}},
        {"kind": "subtotal", "level": 0, "cells": {"cliente": "Estado: SC", "valor": "Soma: R$ 1.234,50"}},
        {"kind": "group", "level": 0, "label": "Estado: RS"},
        {"cells": {"cliente": "Caio", "valor": None}},
        {"kind": "subtotal", "level": 0, "cells": {"cliente": "Estado: RS", "valor": "Soma: R$ 0,00"}},
    ]
    assert p["footer"] == {"cliente": "Total", "valor": "Soma: R$ 1.234,50"}
    assert props(grade)["rows"] == p["rows"], "desenhar duas vezes não repete o subtotal"


def test_grupos_em_niveis_fecham_de_dentro_para_fora() -> None:
    grade = vendas(tot_function_label=False)
    grade.add_group("cidade", totlabels=False, transformer=lambda rotulo, objeto, grade: f"<{rotulo}>")
    grade.add_items(itens())
    linhas = [(x.get("kind"), x.get("level"), x.get("label")) for x in grade.get_rows() if "kind" in x]
    assert linhas == [
        ("group", 0, "Estado: SC"),
        ("group", 1, "<Içara>"),
        ("subtotal", 1, None),
        ("group", 1, "<Criciúma>"),
        ("subtotal", 1, None),
        ("subtotal", 0, None),
        ("group", 0, "Estado: RS"),
        ("group", 1, "<Torres>"),
        ("subtotal", 1, None),
        ("subtotal", 0, None),
    ]
    assert grade.get_rows()[3] == {"kind": "subtotal", "level": 1, "cells": {"valor": "Soma: R$ 1.000,00"}}
    assert grade.get_row(1)["cells"]["cliente"] == "Bia"


def test_grupo_com_modelo_sem_total_e_remapeado() -> None:
    grade = TDataGrid()
    grade.add_column(TDataGridColumn("cliente", "Cliente"))
    with pytest.raises(NucleoError, match="set_group_column"):
        grade.use_group_total()
    grade.set_group_column("estado", "UF {uf}")
    grade.remap_group_column("estado", "uf")
    grade.add_items(itens())
    assert [x["label"] for x in grade.get_rows() if x.get("kind") == "group"] == ["UF SC", "UF RS"]
    assert not [x for x in grade.get_rows() if x.get("kind") == "subtotal"]


@pytest.mark.parametrize(
    ("funcao", "esperado"),
    [("sum", "6,0"), ("min", "1,0"), ("max", "3,0"), ("avg", "2,0"), ("count", "3")],
)
def test_funcoes_de_total(funcao: str, esperado: str) -> None:
    grade = TDataGrid()
    grade.add_column(TDataGridColumn("n", "N")).enable_total(funcao, None, 1, ",", ".")
    grade.add_items([StdClass(n=n) for n in (1, 2, 3)])
    assert grade.get_footer() == {"n": esperado}


def test_total_do_programador_e_transformador() -> None:
    grade = TDataGrid()
    coluna = grade.add_column(TDataGridColumn("n", "N"))
    coluna.set_transformer(lambda valor: f"[{valor}]")
    coluna.set_total_function(lambda valores, objetos: sum(valores) * len(objetos))
    grade.add_items([StdClass(n=1), StdClass(n=2)])
    assert grade.get_footer() == {"n": "[6]"}
    coluna.set_total_function(lambda valores: sum(valores), False)
    assert grade.get_footer() == {"n": 3}
    grade.set_footer({"n": "meu"})
    assert props(grade)["footer"] == {"n": "meu"}


def test_transformador_recebe_a_linha_anterior_e_a_impressao() -> None:
    vistos: list[Any] = []
    grade = TDataGrid()
    coluna = grade.add_column(TDataGridColumn("n", "N"))

    def anotar(valor: Any, objeto: Any, linha: Any, celula: Any, anterior: Any, impressao: bool) -> Any:
        vistos.append((valor, anterior.n if anterior else None, impressao))
        return valor

    coluna.set_transformer(anotar)
    grade.add_items([StdClass(n=1), StdClass(n=2)])
    grade.prepare_for_printing()
    grade.rebuild()
    assert vistos == [(1, None, False), (2, 1, False), (1, None, True), (2, 1, True)]


def test_menu_de_acoes_alinhado_com_os_itens() -> None:
    grade = TDataGrid()
    grade.add_column(TDataGridColumn("nome", "Nome"))
    simples = acao("Editar")
    simples.set_image("far:edit")
    simples.set_title("Editar o cliente")
    grade.add_action(simples)
    menu = TDataGridActionGroup("Mais", "fa:th")
    menu.add_header("Opções")
    menu.add_action(acao("Ver"))
    menu.add_separator()
    menu.add_action(acao("Apagar", ProibidaPage))
    grade.add_action_group(menu)
    grade.add_item(StdClass(id=7, nome="a"))
    p = props(grade)
    assert p["actions"] == [
        {"label": "Editar o cliente", "icon": "far:edit"},
        {
            "kind": "group",
            "label": "Mais",
            "icon": "fa:th",
            "items": [{"header": "Opções"}, {"label": "Ver"}, {"separator": True}, {"label": "Apagar"}],
        },
    ]
    editar, mais = p["rows"][0]["actions"]
    assert editar["params"] == {"key": 7, "id": 7}
    assert mais == [None, editar, None, None], "ação sem permissão some do menu"
    assert list(menu.get_actions()) == [1, 3]
    assert (menu.get_headers(), menu.get_separators()) == ({0: "Opções"}, {2: True})
    assert grade.get_total_columns() == 3


def test_acao_sem_campo_avisa() -> None:
    with pytest.raises(NucleoError, match="on_ver"):
        TDataGrid().add_action(TDataGridAction([TelaPage, "on_ver"]))


def test_busca_no_navegador_balao_e_altura() -> None:
    grade = TDataGrid()
    grade.add_column(TDataGridColumn("nome", "Nome")).enable_search()
    grade.enable_search(TEntry("busca"), "nome, cidade")
    grade.enable_popover("Todos", "{nome}")
    grade.enable_popover("Só da Ana", "<b>{nome}</b>", "left", lambda objeto: objeto.nome == "Ana")
    grade.make_scrollable()
    grade.set_height(300)
    grade.add_items([StdClass(nome="Ana", cidade="Içara"), StdClass(nome="<i>", cidade=None)])
    p = props(grade)
    assert (p["search_input"], p["height"], p["columns"][0]["searchable"]) == ("busca", 300, True)
    ana, outra = p["rows"]
    assert (ana["search_text"], outra["search_text"]) == ("Ana Içara", "<i>")
    assert (ana["popover"]["title"], ana["popover"]["side"]) == ("Só da Ana", "left")
    assert outra["popover"] == {"title": "Todos", "content": ["<i>"]}, "valor não vira marcação"
    with pytest.raises(NucleoError, match="enable_search"):
        grade.enable_search(TEntry("tarde"), "nome")


def test_coluna_com_conta() -> None:
    grade = TDataGrid()
    grade.add_column(TDataGridColumn("total=({qtd} * {preco})", "Total"))
    completo, vazio = StdClass(qtd=2, preco="1.5"), StdClass(qtd=None, preco=3)
    grade.add_items([completo, vazio])
    assert [list(x["cells"].values()) for x in grade.get_rows()] == [[3.0], [None]]
    assert (completo.total, vazio.total) == (3.0, None)


def test_linha_por_comando(requisicao: Any) -> None:
    grade = TDataGrid()
    grade.add_column(TDataGridColumn("nome", "Nome"))
    linha = grade.add_item(StdClass(nome="a"))
    TDataGrid.append_row("g", linha)
    TDataGrid.replace_row_by_id("g", 4, linha)
    TDataGrid.remove_row_by_id("g", 5)
    assert requisicao.comandos == [
        {"command": "grid_row", "grid": "g", "op": "append", "row": {"cells": {"nome": "a"}}},
        {"command": "grid_row", "grid": "g", "op": "replace", "id": "4", "row": {"cells": {"nome": "a"}}},
        {"command": "grid_row", "grid": "g", "op": "remove", "id": "5"},
    ]


def test_consultas_do_datagrid() -> None:
    grade = vendas()
    grade.add_items(itens())
    assert grade.get_row_index("cliente", "Bia") == 1 and grade.get_row_index("cliente", "x") is None
    assert grade.get_output_data()[:2] == [["Cliente", "Valor"], ["Ana", "1000"]]
    grade.clear()
    assert grade.get_rows() == [] and grade.get_footer() == {"cliente": "Total", "valor": "Soma: R$ 0,00"}


def test_paginacao() -> None:
    navegacao = TPageNavigation()
    navegacao.set_action(acao())
    navegacao.set_count(30)
    assert "hidden" not in props(navegacao) and "counters" not in props(navegacao)
    navegacao.hide()
    navegacao.enable_counters()
    assert props(navegacao)["hidden"] is True and props(navegacao)["counters"] is True


def lista() -> TCheckList:
    campo = TCheckList("clientes")
    campo.add_column("id", "Código")
    campo.add_column("nome", "Nome").set_transformer(lambda valor: valor.upper())
    campo.add_items([StdClass(id=1, nome="ana"), StdClass(id=2, nome="bia")])
    return campo


def test_lista_de_marcar(requisicao: Any) -> None:
    from nucleo.control import TAction

    campo = lista()
    campo.set_value([2])
    campo.set_height(200)
    campo.set_select_action(TAction([TelaPage, "on_marcar"]))
    p = props(campo)
    assert p["value"] == ["2"] and p["height"] == 200 and "check_all" not in p
    assert p["rows"][0] == {"id": "1", "cells": {"id": 1, "nome": "ANA"}}
    assert [c["name"] for c in p["columns"]] == ["id", "nome"]
    assert p["select_action"]["method"] == "on_marcar" and p["select_action"]["static"] is True
    campo.disable_check_all()
    assert props(campo)["check_all"] is False
    with pytest.raises(NucleoError):
        campo.set_select_action(TAction([TelaPage, "on_ver"]))
    TCheckList.check_all("f", "clientes")
    TCheckList.check_none("f", "clientes")
    assert [c["state"] for c in requisicao.comandos] == ["check_all", "check_none"]


def test_lista_de_marcar_so_devolve_id_da_lista() -> None:
    campo = lista()
    with escopo_requisicao({"clientes": ["2", "99"]}):
        assert campo.get_post_data() == ["2"]
        campo.set_value_separator(",")
        assert campo.get_post_data() == "2"
    with escopo_requisicao({}):
        assert lista().get_post_data() == []
    campo.set_value("1,2")
    assert props(campo)["value"] == ["1", "2"]


def test_pdf_da_lista_leva_grupos_e_totais(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from reportlab.platypus import SimpleDocTemplate

    class Lista(AdiantiStandardListExportTrait):
        datagrid = vendas()

        def _carregar_tudo(self) -> list[Any]:
            self.datagrid.clear()
            self.datagrid.add_items(itens())
            return itens()

    linhas: list[list[str]] = []
    montar = SimpleDocTemplate.build

    def espiar(documento: Any, conteudo: Any) -> None:
        textos = [[getattr(c, "text", c) for c in linha] for linha in conteudo[0]._cellvalues]
        linhas.extend(textos)
        montar(documento, conteudo)

    monkeypatch.setattr(SimpleDocTemplate, "build", espiar)
    Lista().export_to_pdf(tmp_path / "x.pdf")
    assert (tmp_path / "x.pdf").read_bytes().startswith(b"%PDF")
    assert linhas[1] == ["<b>Estado: SC</b>", ""]
    assert linhas[4] == ["Estado: SC", "Soma: R$ 1.234,50"] and linhas[-1] == ["Total", "Soma: R$ 1.234,50"]
