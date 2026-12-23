"""O mesmo exemplo dos dois lados: o Python gera, e o React desenha.

O outro lado é o tests/nucleo-react/do-python-f3.test.tsx.

Se este teste falhar por mudança de propósito no JSON, rode com `NUCLEO_GRAVAR_EXEMPLO=1` e depois os testes
do React.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pytest

from nucleo.control import TAction, TPage
from nucleo.core import AdiantiApplicationConfig, AdiantiApplicationLoader
from nucleo.core.json_contrato import para_json
from nucleo.util.std_class import StdClass
from nucleo.validator import TRequiredValidator
from nucleo.widget.container import TExpander, TFrame, TNotebook, TPanelGroup, TVBox
from nucleo.widget.datagrid import (
    TDataGrid,
    TDataGridAction,
    TDataGridActionGroup,
    TDataGridColumn,
    TPageNavigation,
)
from nucleo.widget.dialog import TAlert
from nucleo.widget.form import (
    TArrowStep,
    TCheckButton,
    TCheckGroup,
    TCheckList,
    TColor,
    TCombo,
    TDate,
    TDateTime,
    TEntry,
    TFieldList,
    TFile,
    TFormSeparator,
    THidden,
    THtmlEditor,
    TIcon,
    TLabel,
    TLikertScale,
    TModalForm,
    TMultiCombo,
    TMultiEntry,
    TMultiFile,
    TMultiSearch,
    TNumeric,
    TPassword,
    TRadioButton,
    TRadioGroup,
    TSeekButton,
    TSelect,
    TSlider,
    TSortList,
    TSpinner,
    TText,
    TTime,
    TUniqueSearch,
)
from nucleo.widget.wrapper import TQuickForm
from nucleo.wrapper import BootstrapDatagridWrapper, BootstrapFormBuilder, BootstrapNotebookWrapper

ARQUIVO = Path(__file__).parent / "nucleo-react/do-python-f3.json"


class ExemploF3(TPage):
    def on_ver(self, param: Any) -> None: ...

    @staticmethod
    def on_mudar(param: Any) -> None: ...


def ver() -> TAction:
    return TAction([ExemploF3, "on_ver"])


def mudar() -> TAction:
    return TAction([ExemploF3, "on_mudar"])


def _lista_de_campos() -> TFieldList:
    itens = TFieldList("itens")
    produto = TEntry("produto")
    produto.add_validation("Produto", TRequiredValidator())
    itens.add_field("Código", THidden("codigo"), {"uniqid": True})
    itens.add_field("Produto", produto, {"width": "60%"})
    itens.add_field("Valor", TNumeric("valor", 2, ",", ".", True), {"sum": True})
    itens.add_header()
    itens.enable_sorting()
    itens.add_clone_action(mudar())
    itens.add_button_action(mudar(), "fas:eye", "Conferir item")
    itens.set_value(
        [
            StdClass(codigo="a", produto="Tapete", valor="1200.50"),
            StdClass(codigo="b", produto="Faixa", valor="10"),
        ]
    )
    return itens


def _formulario() -> BootstrapFormBuilder:
    form = BootstrapFormBuilder("form_f3")
    form.set_form_title("Todos os campos")
    form.add_expand_button("Recolher", start_hidden=False)
    opcoes = {"a": "Azul", "b": "Bege"}
    form.append_page("Campos")
    com_itens: dict[str, Any] = {
        "Combo": TCombo("combo"),
        "Várias": TSelect("varias"),
        "Várias fechada": TMultiCombo("varias_fechada"),
        "Busca de um": TUniqueSearch("busca_um"),
        "Busca de vários": TMultiSearch("busca_varios"),
        "Rádio": TRadioGroup("radio"),
        "Marcar": TCheckGroup("marcar"),
        "Ordenar": TSortList("ordenar"),
        "Etapas": TArrowStep("etapas"),
        "Escala": TLikertScale("escala"),
    }
    for campo in com_itens.values():
        campo.add_items(opcoes)
        campo.set_value("a")
    outros: dict[str, Any] = {
        "Data": TDate("data"),
        "Data e hora": TDateTime("data_hora"),
        "Hora": TTime("hora"),
        "Senha": TPassword("senha"),
        "Texto longo": TText("texto"),
        "Conteúdo": THtmlEditor("html"),
        "Cor": TColor("cor"),
        "Ícone": TIcon("icone"),
        "Quantidade": TSpinner("quantidade"),
        "Percentual": TSlider("percentual"),
        "Etiquetas": TMultiEntry("etiquetas"),
        "Arquivo": TFile("arquivo"),
        "Arquivos": TMultiFile("arquivos"),
        "Aceito": TCheckButton("aceito"),
        "Avulso": TRadioButton("avulso"),
        "Pessoa": TSeekButton("pessoa"),
    }
    outros["Data"].set_value("2026-12-22")
    outros["Texto longo"].set_value("Duas\nlinhas")
    outros["Conteúdo"].set_value("<p>Olá</p><script>x</script>")
    outros["Etiquetas"].set_value(["um", "dois"])
    outros["Quantidade"].set_range(0, 10, 1)
    outros["Percentual"].set_range(0, 100, 5)
    outros["Pessoa"].set_action(ver())
    for rotulo, campo in {**com_itens, **outros}.items():
        form.add_fields([TLabel(rotulo)], [campo])
    form.append_page("Itens")
    form.add_content([TFormSeparator("Produtos")])
    form.add_fields([_lista_de_campos()])
    lista = TCheckList("clientes")
    lista.add_column("id", "Código")
    lista.add_column("nome", "Cliente")
    lista.add_items([StdClass(id=1, nome="Ana"), StdClass(id=2, nome="Bia")])
    lista.set_value([2])
    form.add_fields([lista])
    form.add_action("Salvar", ver())
    form.add_header_action_link("Voltar", ver(), "fa:arrow-left")
    return form


def _datagrid() -> BootstrapDatagridWrapper:
    grade: Any = BootstrapDatagridWrapper(TDataGrid())
    grade.set_id("grade_f3")
    cliente = grade.add_column(TDataGridColumn("cliente", "Cliente"))
    cliente.enable_search()
    grade.add_column(TDataGridColumn("valor", "Valor", "right")).enable_total("sum", "R$ ")
    grade.add_group("uf", "Estado: ")
    grade.enable_popover("Cliente", "Mora em {uf}")
    menu = TDataGridActionGroup("Mais", "fas:bars")
    menu.add_header("Registro")
    for rotulo in ("Abrir", "Duplicar"):
        acao = TDataGridAction([ExemploF3, "on_ver"])
        acao.set_field("cliente")
        acao.set_label(rotulo)
        menu.add_action(acao)
        menu.add_separator()
    grade.add_action_group(menu)
    grade.make_scrollable()
    grade.set_height(300)
    for uf, nome, valor in (("SC", "Ana <b>", 1000), ("SC", "Bia", "234.5"), ("RS", "Caio", 1)):
        grade.add_item(StdClass(uf=uf, cliente=nome, valor=valor))
    return grade


def exemplo() -> list[Any]:
    abas = BootstrapNotebookWrapper(TNotebook())
    abas.append_page("Aba um", "conteúdo um")
    abas.append_page("Aba dois", "conteúdo dois")
    abas.set_tabs_direction("left", [3, 9])

    central = TModalForm("form_central")
    central.set_form_title("Entrar no sistema")
    central.add_row_field("Usuário", TEntry("login"), True)
    central.add_row_content("Esqueceu a senha?")
    central.add_action("Continuar", ver())

    rapido = TQuickForm("form_rapido")
    rapido.set_form_title("Formulário rápido")
    rapido.add_quick_field("Apelido", TEntry("apelido"), 200, TRequiredValidator())
    rapido.add_quick_field("Escondido", THidden("escondido"))
    rapido.add_quick_action("Gravar rápido", ver())

    navegacao = TPageNavigation()
    navegacao.set_action(ver())
    navegacao.set_count(45)
    navegacao.set_limit(10)
    navegacao.set_page(1)

    moldura = TFrame()
    moldura.set_legend("Moldura")
    moldura.add("dentro da moldura")
    expansor = TExpander("Mais filtros")
    expansor.add("dentro do expansor")
    painel = TPanelGroup("Painel da grade")
    painel.add(_datagrid())
    painel.add_footer(navegacao)
    pecas = [TAlert("info", "Um aviso"), moldura, expansor, abas, central, rapido, painel, _formulario()]
    return [TVBox.pack(*pecas).show()]


@pytest.fixture(autouse=True)
def tela(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(AdiantiApplicationLoader._carregadas, "ExemploF3", ExemploF3)
    AdiantiApplicationConfig.load(
        {
            "general": {"application": "teste", "debug": "1", "seed": "x" * 40},
            "permission": {"public_classes": ["ExemploF3"]},
        }
    )


def _sem_assinatura(valor: Any) -> Any:
    """`signed` muda a cada sessão e a cada segundo: no arquivo fica um texto fixo."""
    if isinstance(valor, dict):
        return {k: "assinado" if k == "signed" else _sem_assinatura(v) for k, v in valor.items()}
    return [_sem_assinatura(v) for v in valor] if isinstance(valor, list) else valor


def test_exemplo_igual_ao_do_react() -> None:
    gerado = json.dumps(_sem_assinatura(para_json(exemplo())), ensure_ascii=False, indent=1) + "\n"
    if os.environ.get("NUCLEO_GRAVAR_EXEMPLO"):
        ARQUIVO.write_text(gerado, "utf-8", newline="\n")
    assert json.loads(gerado) == json.loads(ARQUIVO.read_text("utf-8"))
