from pathlib import Path
from typing import Any

import pytest
from modelos import criar_tabelas

from nucleo.core.excecoes import NucleoError
from nucleo.database import TConnection, TCriteria, TDatabase, TTransaction


@pytest.fixture
def conn(banco: dict[str, Any]) -> Any:
    with TTransaction.open("teste") as aberta:
        criar_tabelas(aberta)
        for id_, nome, uf in ((1, "Içara", "SC"), (2, "Curitiba", "PR"), (3, "Rio", "RJ")):
            TDatabase.insert_data(aberta, "cidade", {"id": id_, "nome": nome, "uf": uf})
        yield aberta


def test_tabela_e_coluna(conn: Any) -> None:
    TDatabase.create_table(conn, "x", {"id": "INTEGER", "a": "TEXT"})
    TDatabase.add_column(conn, "x", "b", "INTEGER", "DEFAULT 5")
    TDatabase.insert_data(conn, "x", {"id": 1})
    assert TDatabase.get_row_data(conn, "x") == {"id": 1, "a": None, "b": 5}
    TDatabase.drop_column(conn, "x", "b")
    assert TDatabase.get_row_data(conn, "x") == {"id": 1, "a": None}
    TDatabase.drop_table(conn, "x")
    TDatabase.drop_table(conn, "x", ifexists=True)


def test_dados(conn: Any) -> None:
    sc = TCriteria.create({"uf": "SC"})
    TDatabase.insert_data(conn, "cidade", {"id": 9, "uf": "SC"}, avoid_criteria=sc)
    assert TDatabase.count_data(conn, "cidade") == 3
    TDatabase.update_data(conn, "cidade", {"nome": "d'água"}, sc)
    assert TDatabase.get_row_data(conn, "cidade", sc) == {"id": 1, "nome": "d'água", "uf": "SC"}
    assert sc.get_property("limit") is None
    TDatabase.clear_data(conn, "cidade", sc)
    assert TDatabase.count_data(conn, "cidade", sc) == 0
    assert TDatabase.get_row_data(conn, "cidade", sc) is None
    assert TDatabase.execute(conn, "SELECT max(id) FROM cidade").fetch_column() == 3
    TDatabase.batch_execute(conn, ["DELETE FROM cidade WHERE id = 2", ""])
    assert TDatabase.count_data(conn, "cidade") == 1


def test_get_data_com_mapa_e_acao(conn: Any) -> None:
    sql = "SELECT id, nome FROM cidade WHERE id < :max ORDER BY id"
    assert [r["id"] for r in TDatabase.get_data(conn, sql, None, {"max": 3})] == [1, 2]
    mapa = [
        ["id", "codigo"],
        ["nome", "titulo", lambda valor, linha: f"{linha['id']}-{valor}"],
        ["VAL:x", "fixo"],
    ]
    dados = TDatabase.get_data(conn, sql, mapa, {"max": 2})
    assert dados == [{"codigo": 1, "titulo": "1-Içara", "fixo": "x"}]
    vistos: list[Any] = []
    assert TDatabase.get_data(conn, sql, None, {"max": 3}, vistos.append) is None
    assert len(vistos) == 2


@pytest.mark.parametrize("lote", [1, 2, 10])
def test_copia_entre_tabelas(conn: Any, lote: int) -> None:
    mapa = [["id", "id"], ["nome", "nome", lambda v, _: v.upper()]]
    TDatabase.copy_data(conn, conn, "cidade", "grupo", mapa, TCriteria.create({"uf": "SC"}), lote)
    assert TDatabase.get_data(conn, "SELECT * FROM grupo") == [{"id": 1, "nome": "IÇARA"}]
    TDatabase.clear_data(conn, "grupo")
    TDatabase.copy_query(
        conn, conn, "SELECT id, nome FROM cidade WHERE id > ?", "grupo", mapa, [1], lote, auto_commit=2
    )
    assert TDatabase.count_data(conn, "grupo") == 2


def test_exporta_e_importa_csv(conn: Any, tmp_path: Path) -> None:
    arquivo = tmp_path / "c.csv"
    TDatabase.update_data(conn, "cidade", {"nome": 'Rio; "o belo"'}, TCriteria.create({"id": 3}))
    TDatabase.export_to_file(conn, "cidade", arquivo, [["id", "cod"], ["nome", "nome"]], separator=";")
    assert arquivo.read_text("utf-8").splitlines()[0] == "cod;nome"
    TDatabase.import_from_file(arquivo, conn, "grupo", [["cod", "id"], ["nome", "nome"]], ";", 2)
    nomes = TDatabase.get_data(conn, "SELECT nome FROM grupo ORDER BY id")
    assert [n["nome"] for n in nomes] == ["Içara", "Curitiba", 'Rio; "o belo"']
    with pytest.raises(NucleoError):
        TDatabase.import_from_file(tmp_path / "nada.csv", conn, "grupo", [])


def test_create_database(banco: dict[str, Any], tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "app/database").mkdir(parents=True)
    with TTransaction.open_fake("teste") as conn:
        with pytest.raises(NucleoError):
            TDatabase.create_database(conn, 'x"; DROP')
        with pytest.raises(NucleoError):
            TDatabase.create_database(conn, "x", "dono ruim")
        TDatabase.create_database(conn, "nova_base")
        if banco["type"] == "sqlite":
            assert (tmp_path / "app/database/nova_base.db").exists()
            return
        with TConnection.open_array({**banco, "name": "nova_base", "opts": {}}) as nova:
            assert nova.query("SELECT current_database() AS b").fetch() == {"b": "nova_base"}
            nova.close()
        conn.exec("DROP DATABASE nova_base")
