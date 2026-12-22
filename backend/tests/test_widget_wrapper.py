"""Componentes que carregam os itens do banco: no JSON saem com o tipo da classe de base."""

from __future__ import annotations

from typing import Any

import pytest

from nucleo.core import AdiantiApplicationConfig
from nucleo.core.contexto import com_params, requisicao_atual
from nucleo.core.excecoes import NucleoError
from nucleo.database import TCriteria, TFilter, TTransaction
from nucleo.service import AdiantiAutocompleteService, AdiantiMultiSearchService
from nucleo.util.std_class import StdClass
from nucleo.widget.form import TCheckList, TEntry, TFieldList
from nucleo.widget.wrapper import (
    TDBArrowStep,
    TDBCheckGroup,
    TDBCheckList,
    TDBCombo,
    TDBEntry,
    TDBMultiCombo,
    TDBMultiSearch,
    TDBRadioGroup,
    TDBSeekButton,
    TDBSelect,
    TDBSortList,
    TDBUniqueSearch,
)
from tests.modelos import Cidade, criar_tabelas

TODAS = [["2", "Criciúma"], ["1", "Içara"], ["3", "São Paulo"]]


@pytest.fixture(autouse=True)
def dados(banco: dict[str, Any]) -> None:
    AdiantiApplicationConfig.load(
        {
            "general": {"application": "teste", "debug": "1", "seed": "x" * 40},
            "permission": {
                "public_classes": ["AdiantiMultiSearchService", "AdiantiAutocompleteService", "TStandardSeek"]
            },
        }
    )
    with TTransaction.open("teste") as conn:
        criar_tabelas(conn)
        for id, nome, uf in ((1, "Içara", "SC"), (2, "Criciúma", "SC"), (3, "São Paulo", "SP")):
            Cidade.create({"id": id, "nome": nome, "uf": uf})


def props(no: Any, tipo: str) -> dict[str, Any]:
    desenho = no.show()
    assert desenho is not None and desenho["type"] == tipo
    return desenho["props"]


def de_sc() -> TCriteria:
    return TCriteria.create({"uf": "SC"})


@pytest.mark.parametrize(
    ("classe", "tipo"),
    [
        (TDBCombo, "TCombo"),
        (TDBSelect, "TSelect"),
        (TDBMultiCombo, "TMultiCombo"),
        (TDBSortList, "TSortList"),
        (TDBCheckGroup, "TCheckGroup"),
        (TDBRadioGroup, "TRadioGroup"),
        (TDBArrowStep, "TArrowStep"),
    ],
)
def test_itens_do_banco(classe: Any, tipo: str) -> None:
    assert props(classe("c", "teste", Cidade, "id", "nome", "nome"), tipo)["items"] == TODAS
    criterio = de_sc()
    campo = classe("c", "teste", "Cidade", "id", "{nome}/{uf}", None, criterio)
    assert sorted(props(campo, tipo)["items"]) == [["1", "Içara/SC"], ["2", "Criciúma/SC"]]
    assert not criterio.get_property("order"), "o critério de quem chamou não muda"
    with pytest.raises(NucleoError, match="value"):
        classe("c", "teste", Cidade, "id", " ")


def test_modelo_sem_ordem_ordena_pelo_rotulo() -> None:
    assert list(TDBCombo.get_items_from_model("teste", Cidade, "id", "{nome}")) == [2, 1, 3]


def test_usa_a_transacao_aberta() -> None:
    with TTransaction.open("teste"):
        Cidade.create({"id": 9, "nome": "Nova", "uf": "RS"})
        assert ["9", "Nova"] in props(TDBCombo("c", "teste", Cidade, "id", "nome"), "TCombo")["items"]
        assert TTransaction.get_database() == "teste"


def test_recarregar_do_banco(requisicao: Any) -> None:
    for classe in (TDBCombo, TDBSelect, TDBMultiCombo, TDBCheckGroup, TDBRadioGroup):
        classe.reload_from_model("f", "c", "teste", Cidade, "id", "nome", "nome", de_sc())
    assert [c["items"] for c in requisicao.comandos] == [TODAS[:2]] * 5
    assert {c["command"] for c in requisicao.comandos} == {"reload_combo"}


def test_etapas_com_cor_do_banco() -> None:
    campo = TDBArrowStep("c", "teste", Cidade, "id", "nome", "id")
    campo.set_color_column("uf")
    assert props(campo, "TArrowStep")["items"][0] == ["1", "Içara", "SC"]


def test_lista_de_marcar_do_banco() -> None:
    campo = TDBCheckList("c", "teste", Cidade, "id", "{nome} ({uf})", "id", de_sc())
    p = props(campo, "TCheckList")
    assert p["rows"][0] == {"id": "1", "cells": {"{nome} ({uf})": "Içara (SC)"}} and len(p["rows"]) == 2
    varias = TCheckList("c")
    varias.add_column("nome", "Nome")
    varias.set_id_column("id")
    varias.fill_with("teste", Cidade, "id", "nome")
    assert [linha["id"] for linha in props(varias, "TCheckList")["rows"]] == ["2", "1", "3"]


def test_sugestoes_do_banco() -> None:
    campo = TDBEntry("c", "teste", Cidade, "nome", "nome", de_sc())
    campo.set_display_mask("{nome} - {uf}")
    p = props(campo, "TEntry")
    servico = p["completion_service"]
    assert (servico["class"], servico["method"], servico["static"], p["min_length"]) == (
        "AdiantiAutocompleteService",
        "on_search",
        True,
        1,
    )
    AdiantiAutocompleteService.on_search({**servico["params"], "value": "ri"})
    assert requisicao_atual().dados == ["Criciúma - SC"]


def test_busca_no_banco() -> None:
    campo = TDBMultiSearch("c", "teste", Cidade, "id", "nome,uf", "nome", de_sc())
    campo.set_min_length(1)
    campo.set_mask("{nome}/{uf}")
    campo.set_value([1, 3, "x"])
    p = props(campo, "TMultiSearch")
    assert p["items"] == [["1", "Içara/SC"]], "fora do critério o rótulo não aparece"
    assert p["value"] == ["1", "3", "x"]
    AdiantiMultiSearchService.on_search({**p["service"]["params"], "value": "sc"})
    assert requisicao_atual().dados == [[2, "Criciúma/SC"], [1, "Içara/SC"]]
    AdiantiMultiSearchService.on_search({**p["service"]["params"], "value": "1"})
    assert requisicao_atual().dados == [[1, "Içara/SC"]]
    campo.disable_id_search()
    campo.set_filter_columns(["nome"])
    parametros = props(campo, "TMultiSearch")["service"]["params"]
    AdiantiMultiSearchService.on_search({**parametros, "value": "1"})
    assert requisicao_atual().dados == []


def test_busca_de_um_so() -> None:
    campo = TDBUniqueSearch("c", "teste", Cidade, "id", "nome")
    campo.set_value(3)
    p = props(campo, "TUniqueSearch")
    assert (p["value"], p["items"]) == ("3", [["3", "São Paulo"]])
    with com_params({"c": "2"}):
        assert campo.get_post_data() == "2"


def test_busca_dentro_da_lista_de_campos_leva_os_rotulos() -> None:
    itens = TFieldList("itens")
    itens.add_field("Cidade", TDBUniqueSearch("cidade_id", "teste", Cidade, "id", "nome"))
    itens.set_value([StdClass(cidade_id=1), StdClass(cidade_id=3)])
    p = props(itens, "TFieldList")
    assert p["rows"] == [{"cidade_id": "1"}, {"cidade_id": "3"}]
    assert p["fields"][0]["field"]["props"]["items"] == [["1", "Içara"], ["3", "São Paulo"]]


def test_codigo_com_busca_pronta(requisicao: Any) -> None:
    from nucleo.base import TStandardSeek

    campo = TDBSeekButton("cidade_id", "teste", "f", Cidade, "nome", criteria=de_sc())
    descricao = TEntry("cidade_nome")
    campo.set_auxiliar(descricao)
    campo.set_display_mask("{nome}/{uf}")
    campo.set_value(1)
    p = props(campo, "TSeekButton")
    assert (p["action"]["class"], p["action"]["method"]) == ("TStandardSeek", "on_setup")
    assert p["auxiliar"]["props"]["value"] == "Içara/SC"
    TStandardSeek.on_select({**p["exit_action"]["params"], "key": "2"})
    assert requisicao.comandos[-1]["data"] == {"cidade_id": 2, "cidade_nome": "Criciúma/SC"}
    campo.set_value(3)
    assert descricao.get_value() is None, "registro fora do critério não aparece"


def test_criterio_com_filtro_continua_valendo() -> None:
    criterio = TCriteria()
    criterio.add(TFilter("id", ">", 1))
    assert [
        chave
        for chave, _ in props(TDBCombo("c", "teste", Cidade, "id", "nome", "id", criterio), "TCombo")["items"]
    ] == ["2", "3"]
