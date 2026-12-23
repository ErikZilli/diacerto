"""Um banco por unidade: a conexão que aponta para o banco guardado na sessão."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from app.service.system.SystemDatabaseInformationService import SystemDatabaseInformationService
from nucleo.core import NucleoError
from nucleo.database import TConnection, TTransaction
from nucleo.registry import TSession
from tests.apoio_app import APP


@pytest.fixture
def unidades(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    monkeypatch.setattr(TConnection, "_cache", {})
    monkeypatch.setattr(TConnection, "_config_path", tmp_path)
    for nome in ("unit_a", "unit_b"):
        (tmp_path / f"{nome}.toml").write_text(
            f'type = "sqlite"\nname = "{(tmp_path / nome).as_posix()}.db"\n', "utf-8"
        )
        with TTransaction.open(nome) as conexao:
            conexao.query("create table t (nome text)")
            conexao.query(f"insert into t values ('{nome}')")
    (tmp_path / "unit_database.toml").write_text(
        (APP / "config/unit_database.toml").read_text("utf-8"), "utf-8"
    )
    yield tmp_path
    TSession.set_value("unit_database", None)


def test_abre_o_banco_da_unidade_da_sessao(unidades: Path) -> None:
    for nome in ("unit_a", "unit_b", "unit_a"):  # troca de unidade sem reiniciar
        TSession.set_value("unit_database", nome)
        with TTransaction.open("unit_database") as conexao:
            assert conexao.query("select nome from t").fetch_all()[0]["nome"] == nome


@pytest.mark.parametrize("valor", [None, "", "nao_existe", "unit_database", "../unit_a"])
def test_sem_banco_na_sessao_nao_abre_nenhum(unidades: Path, valor: str | None) -> None:
    TSession.set_value("unit_database", valor)
    with pytest.raises(NucleoError), TTransaction.open("unit_database"):
        pass


def test_a_lista_de_bancos_so_tem_os_de_verdade() -> None:
    assert list(SystemDatabaseInformationService.get_databases()) == ["communication", "log", "permission"]
