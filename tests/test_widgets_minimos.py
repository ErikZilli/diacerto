from __future__ import annotations

from typing import Any

import pytest

from nucleo.control import TPage
from nucleo.core.contexto import escopo_requisicao
from nucleo.core.excecoes import NucleoError, ValidacaoError
from nucleo.util.std_class import StdClass
from nucleo.validator import TEmailValidator, TRequiredValidator
from nucleo.widget.container import TPanelGroup
from nucleo.widget.datagrid import TDataGrid, TDataGridAction, TDataGridColumn, TPageNavigation
from nucleo.widget.form import TCombo, TDate, TEntry, TForm
from nucleo.widget.form.tfield import TField


class Tela(TPage):
    def on_ver(self, param: Any) -> None: ...


@pytest.mark.parametrize(
    ("enviado", "gravado"),
    [("22/12/2026", "2026-12-22"), ("", ""), ("31/02/2026", "31/02/2026"), ("xx", "xx")],
)
def test_data_enviada_vai_para_o_formato_do_banco(enviado: str, gravado: str) -> None:
    with escopo_requisicao({"dia": enviado}):
        campo = TDate("dia")
        campo.set_value(campo.get_post_data())
        assert campo.get_value() == gravado
        if enviado in ("31/02/2026", "xx"):
            with pytest.raises(ValidacaoError):
                campo.validate()
        else:
            campo.validate()


def test_data_do_banco_vai_para_a_mascara() -> None:
    campo = TDate("dia")
    for valor in ("2026-12-22", "2026-12-22 10:30:00"):
        campo.set_value(valor)
        assert campo.show()["props"]["value"] == "22/12/2026"  # type: ignore[index]
    assert TDate.date2us("22/12/2026") == "2026-12-22"


def test_mascara_so_troca_quando_pedido() -> None:
    with escopo_requisicao({"v": "1.234,56", "cpf": "111.222.333-44"}):
        valor, cpf = TEntry("v"), TEntry("cpf")
        valor.set_numeric_mask(2, ",", ".", True)
        cpf.set_mask("999.999.999-99")
        assert (valor.get_post_data(), cpf.get_post_data()) == ("1234.56", "111.222.333-44")
        cpf.set_mask("999.999.999-99", True)
        assert cpf.get_post_data() == "11122233344"


def test_formulario_junta_os_erros_e_so_le_os_seus_campos() -> None:
    form = TForm("f")
    nome, email = TEntry("nome"), TEntry("email")
    nome.add_validation("Nome", TRequiredValidator())
    email.add_validation("E-mail", TEmailValidator())
    form.set_fields([nome, email])
    with escopo_requisicao({"nome": "", "email": "x", "admin": "1"}):
        assert dict(iter(form.get_data())) == {"nome": "", "email": "x"}
        with pytest.raises(ValidacaoError) as erro:
            form.validate()
    assert (erro.value.form, set(erro.value.campos)) == ("f", {"nome", "email"})
    with pytest.raises(NucleoError):
        form.add_field(TEntry("nome"))
    assert nome.show()["props"]["required"] is True  # type: ignore[index]
    form.silent_field("nome")
    assert "nome" not in dict(iter(form.get_data()))


def test_comandos_de_campo(requisicao: Any) -> None:
    TField.disable_field("f", "a")
    TForm.send_data("f", {"a": 1})
    TCombo.reload("f", "c", {1: "um"}, True)
    assert requisicao.comandos == [
        {"command": "field_state", "form": "f", "field": "a", "state": "disable"},
        {"command": "send_data", "form": "f", "data": {"a": 1}},
        {"command": "reload_combo", "form": "f", "field": "c", "items": [["1", "um"]], "default_option": ""},
    ]


def test_datagrid_condicao_transformador_e_modelo() -> None:
    grade = TDataGrid()
    coluna = grade.add_column(TDataGridColumn("nome", "Nome"))
    coluna.set_transformer(lambda valor, objeto, linha: f"{valor}!")
    grade.add_column(TDataGridColumn("{id} - {nome}", "Tudo"))
    acao = TDataGridAction([Tela, "on_ver"])
    acao.set_field("id")
    acao.set_display_condition(lambda objeto: objeto.id > 1)
    grade.add_action(acao, "Ver")
    grade.add_items([StdClass(id=1, nome="{x}"), StdClass(id=2, nome="b")])
    primeira, segunda = grade.get_rows()
    assert primeira["cells"] == {"nome": "{x}!", "{id} - {nome}": "1 - {x}"} and primeira["actions"] == [None]
    assert segunda["actions"] == [{"disabled": True}], "sem permissão o botão vem desabilitado"
    with pytest.raises(NucleoError, match="NULL|nulo"):
        acao.prepare(StdClass(nome="x"))
    with pytest.raises(NucleoError, match="set_field"):
        TDataGridAction([Tela, "on_ver"]).prepare(StdClass(id=1))


def test_paginacao_sem_acao_avisa_e_painel() -> None:
    with pytest.raises(NucleoError):
        TPageNavigation().show()
    painel = TPanelGroup.pack("T", "corpo", "pe").show()
    assert painel == {"type": "TPanelGroup", "props": {"title": "T", "footer": ["pe"]}, "children": ["corpo"]}
