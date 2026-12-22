"""Montagem de SQL, sem banco."""

import re
from datetime import date

import pytest

from nucleo.core.excecoes import NucleoError
from nucleo.database import (
    TCriteria,
    TExpression,
    TFilter,
    TSqlDelete,
    TSqlInsert,
    TSqlMultiInsert,
    TSqlSelect,
    TSqlUpdate,
)
from nucleo.registry import TSession


def norm(sql: str) -> str:
    """Troca :par_123 por ? para comparar."""
    return re.sub(r":par_\d+", "?", sql)


@pytest.mark.parametrize(
    ("filtro", "sql", "valores"),
    [
        (TFilter("nome", "=", "ana"), "nome = ?", ["ana"]),
        (TFilter("id", ">", 5), "id > ?", [5]),
        (TFilter("id", "in", [1, "b", None]), "id in (?,?)", [1, "b"]),
        (TFilter("id", "IN", []), "1 = 0", []),
        (TFilter("id", "NOT IN", []), "1 = 1", []),
        (TFilter("x", "IS", None), "x IS NULL", []),
        (TFilter("ativo", "=", True), "ativo = TRUE", []),
        (TFilter("d", "BETWEEN", -5, 0), "d BETWEEN ? AND ?", [-5, 0]),
        (TFilter("d", "=", date(2026, 1, 2)), "d = ?", [date(2026, 1, 2)]),
        (TFilter("a", "=", "NOESC:b + 1"), "a = b + 1", []),
        (
            TFilter("a", "in", "(SELECT id FROM t WHERE x = :[v]:)"),
            "a in (SELECT id FROM t WHERE x = ?)",
            ["v"],
        ),
        (TFilter("a", "=", "(SELECT 1)", literal=True), "a = ?", ["(SELECT 1)"]),
    ],
)
def test_filtro_preparado(filtro: TFilter, sql: str, valores: list) -> None:
    assert norm(filtro.dump(True)) == sql
    assert list(filtro.get_prepared_vars().values()) == valores


def test_filtro_sem_preparar_escapa_aspas() -> None:
    assert TFilter("n", "=", "d'água").dump() == "n = 'd''água'"
    assert TFilter("n", "in", ["a'b", 2]).dump() == "n in ('a''b',2)"


def test_filtro_com_variavel_de_sessao_vira_parametro() -> None:
    TSession.set_value("userid", 7)
    filtro = TFilter("user_id", "=", "{session.userid}")
    assert norm(filtro.dump(True)) == "user_id = ?"
    assert list(filtro.get_prepared_vars().values()) == [7]
    TSession.del_value("userid")
    assert filtro.dump(True) == "user_id = NULL"


def test_filtro_com_subselect_em_objeto() -> None:
    sub = TSqlSelect()
    sub.set_entity("t")
    sub.add_column("id")
    sub.set_criteria(TCriteria.create({"x": 9}))
    filtro = TFilter("id", "in", sub)
    assert norm(filtro.dump(True)) == "id in (SELECT id FROM t WHERE (x = ?))"
    assert list(filtro.get_prepared_vars().values()) == [9]


def test_filtro_sem_diferenciar_caixa() -> None:
    filtro = TFilter("nome", "ilike", "%a%")
    filtro.set_case_insensitive(True)
    assert norm(filtro.dump(True)) == "UPPER(nome) LIKE UPPER(?)"


def test_criterio_combina_e_aninha() -> None:
    dentro = TCriteria()
    dentro.add(TFilter("a", "=", 1))
    dentro.add(TFilter("b", "=", 2), TExpression.OR_OPERATOR)
    fora = TCriteria()
    assert fora.is_empty()
    assert fora.dump() == ""
    fora.add(dentro)
    fora.add(TFilter("c", "=", 3))
    assert fora.dump() == "((a = 1 OR b = 2) AND c = 3)"
    outro = TCriteria.create({"d": 4}, {"order": "d", "limit": None})
    outro.merge_criteria(dentro)
    assert outro.dump() == "(d = 4 AND a = 1 OR b = 2)"
    assert outro.get_property("order") == "d"
    outro.reset_properties()
    assert outro.get_property("order") is None


def test_clone_do_criterio_e_independente() -> None:
    um = TCriteria.create({"a": 1}, {"order": "a"})
    dois = um.clone()
    dois.add(TFilter("b", "=", 2))
    dois.set_property("order", "b")
    assert (um.dump(), um.get_property("order")) == ("(a = 1)", "a")


def test_set_properties_vem_do_navegador_e_so_aceita_coluna() -> None:
    criterio = TCriteria()
    criterio.set_properties({"order": "t.nome", "direction": "desc", "offset": "20", "limit": "999"})
    assert [criterio.get_property(p) for p in ("order", "direction", "offset", "limit")] == [
        "t.nome", "desc", 20, None,
    ]  # fmt: skip
    criterio.set_properties({"order": "nome asc, id desc"})
    criterio.set_properties(None)
    with pytest.raises(NucleoError):
        criterio.set_properties({"order": "(SELECT senha FROM usuario)"})
    with pytest.raises(NucleoError):
        criterio.set_properties({"offset": "1; DROP TABLE x"})


def test_select_completo() -> None:
    sql = TSqlSelect()
    sql.set_entity("t")
    sql.add_column("a")
    sql.add_column("b")
    sql.set_criteria(
        TCriteria.create(
            {"x": 1}, {"group": ["a", "b"], "order": "a", "direction": "desc", "limit": 5, "offset": 10}
        )
    )
    assert sql.get_instruction() == (
        "SELECT a,b FROM t WHERE (x = 1) GROUP BY a,b ORDER BY a desc LIMIT 5 OFFSET 10"
    )


def test_direcao_invalida_e_descartada() -> None:
    sql = TSqlSelect()
    sql.set_entity("t")
    sql.add_column("*")
    sql.set_criteria(TCriteria.create(None, {"order": "a", "direction": "desc; DROP"}))
    assert sql.get_instruction() == "SELECT * FROM t ORDER BY a"


def test_insert() -> None:
    sql = TSqlInsert()
    sql.set_entity("t")
    for coluna, valor in {"a": "x'y", "b": 0, "c": "", "d": None, "e": False, "f": [1], "g": 1}.items():
        sql.set_row_data(coluna, valor)
    sql.unset_row_data("g")
    assert sql.get_instruction() == "INSERT INTO t (a, b, c, d, e) VALUES ('x''y', 0, NULL, NULL, FALSE)"
    assert norm(sql.get_instruction(True)) == "INSERT INTO t (a, b, c, d, e) VALUES (?, ?, NULL, NULL, FALSE)"
    assert list(sql.get_prepared_vars().values()) == ["x'y", 0]
    with pytest.raises(NucleoError):
        sql.set_criteria(TCriteria())


def test_insert_trata_texto_perigoso_como_texto() -> None:
    sql = TSqlInsert()
    sql.set_entity("t")
    sql.set_row_data("a", "(SELECT 1)")
    assert norm(sql.get_instruction(True)) == "INSERT INTO t (a) VALUES (?)"


def test_update() -> None:
    sql = TSqlUpdate()
    sql.set_entity("t")
    assert sql.get_instruction() == ""
    sql.set_row_data("a", "x")
    sql.set_row_data("b", "NOESC:b + 1")
    sql.set_row_data("c", "NOESC:livre", literal=True)
    sql.set_row_data("d", "texto :[a]: comum")
    sql.set_criteria(TCriteria.create({"id": 3}))
    assert norm(sql.get_instruction(True)) == "UPDATE t SET a = ?, b = b + 1, c = ?, d = ? WHERE (id = ?)"
    assert list(sql.get_prepared_vars().values()) == ["x", "NOESC:livre", "texto :[a]: comum", 3]


def test_log_esconde_segredo_mas_a_instrucao_nao() -> None:
    sql = TSqlUpdate()
    sql.set_entity("u")
    sql.set_row_data("password", "hash")
    sql.set_row_data("nome", "ana")
    assert sql.get_log_instruction() == "UPDATE u SET password = '[REDACTED]', nome = 'ana'"
    assert sql.get_instruction() == "UPDATE u SET password = 'hash', nome = 'ana'"


def test_delete_e_multi_insert() -> None:
    apaga = TSqlDelete()
    apaga.set_entity("t")
    assert apaga.get_instruction() == "DELETE FROM t"
    apaga.set_criteria(TCriteria.create({"a": 1}))
    assert apaga.get_instruction() == "DELETE FROM t WHERE (a = 1)"
    varios = TSqlMultiInsert()
    varios.set_entity("t")
    assert varios.get_instruction() == ""
    varios.add_row_values({"a": 1, "b": "x"})
    varios.add_row_values({"b": "", "a": 2})
    assert varios.get_instruction() == "INSERT INTO t (a,b) VALUES (1,'x'),(2,NULL)"
    assert norm(varios.get_instruction(True)) == "INSERT INTO t (a,b) VALUES (?,?),(?,NULL)"


@pytest.mark.parametrize("coluna", ["nome) SELECT 9, senha FROM usuario --", "a = 1, b", "", 'a"b', "a.b"])
def test_nome_de_coluna_inventado_e_recusado(coluna: str) -> None:
    """`Modelo.create(param)`: as chaves do JSON também são de quem manda o pedido."""
    for gravar in (
        lambda: TSqlInsert().set_row_data(coluna, 1),
        lambda: TSqlUpdate().set_row_data(coluna, 1),
        lambda: TSqlMultiInsert().add_row_values({coluna: 1}),
    ):
        with pytest.raises(NucleoError, match="inválido"):
            gravar()


def test_nome_de_coluna_com_acento_e_com_aspas() -> None:
    sql = TSqlInsert()
    sql.set_entity("t")
    sql.set_row_data("situação", 1)
    sql.set_row_data('"Meu Campo"', 2)
    assert norm(sql.get_instruction(True)) == 'INSERT INTO t (situação, "Meu Campo") VALUES (?, ?)'
