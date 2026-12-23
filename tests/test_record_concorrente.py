"""Duas transações ao mesmo tempo, no PostgreSQL. No SQLite só uma grava por vez."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from typing import Any

import pytest

from nucleo.database import TRecord, TTransaction


class Linha(TRecord):
    TABLENAME = "linha"
    PRIMARYKEY = "id"
    IDPOLICY = "max"


def test_codigo_maior_mais_um_nao_se_repete_entre_transacoes(banco: dict[str, Any]) -> None:
    if banco["type"] != "pgsql":
        pytest.skip("só o PostgreSQL grava ao mesmo tempo")
    with TTransaction.open("teste") as conn:
        conn.exec("CREATE TABLE linha (id integer PRIMARY KEY, nome text)")
    juntas = Barrier(6)

    def gravar(quem: int) -> None:
        for vez in range(5):
            juntas.wait(30)
            with TTransaction.open("teste"):
                for _ in range(2):
                    Linha.create({"nome": f"{quem}-{vez}"})

    with ThreadPoolExecutor(6) as varias:
        list(varias.map(gravar, range(6)))
    with TTransaction.open("teste"):
        assert sorted(linha.id for linha in Linha.get()) == list(range(1, 61))
