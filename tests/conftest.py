"""Fixtures: requisição limpa por teste e os dois bancos (SQLite e PostgreSQL embutido)."""

from __future__ import annotations

import os
import uuid
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import psycopg
import pytest

from nucleo.core.adianti_application_config import AdiantiApplicationConfig
from nucleo.core.adianti_application_loader import AdiantiApplicationLoader
from nucleo.core.contexto import escopo_requisicao
from nucleo.core.relogio import definir_relogio
from nucleo.registry import TAPCache


class RelogioFixo:
    def __init__(self, momento: datetime) -> None:
        self.momento = momento

    def agora(self) -> datetime:
        return self.momento


@pytest.fixture(autouse=True)
def requisicao() -> Iterator[Any]:
    AdiantiApplicationConfig.load({"general": {"application": "teste", "debug": "1"}})
    AdiantiApplicationLoader.set_root("sem_aplicacao")  # o teste do Núcleo não enxerga as classes de app/
    TAPCache.clear()
    with escopo_requisicao() as atual:
        yield atual


@pytest.fixture
def relogio() -> RelogioFixo:
    fixo = RelogioFixo(datetime(2026, 12, 22, 10, 30, 0))
    definir_relogio(fixo)
    return fixo


@pytest.fixture(scope="session")
def postgres_uri(tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    """Usa NUCLEO_TEST_PG_URI se existir (CI); senão sobe o PostgreSQL embutido do pgserver."""
    if uri := os.environ.get("NUCLEO_TEST_PG_URI"):
        yield uri
        return
    pgserver = pytest.importorskip("pgserver")
    servidor = pgserver.get_server(tmp_path_factory.mktemp("pg"))
    yield servidor.get_uri()
    servidor.cleanup()


@pytest.fixture(params=["sqlite", "pgsql"])
def banco(request: pytest.FixtureRequest, tmp_path: Path) -> Iterator[dict[str, Any]]:
    """Banco vazio, só deste teste, registrado com o nome "teste"."""
    from nucleo.database import TConnection

    if request.param == "sqlite":
        info: dict[str, Any] = {"type": "sqlite", "name": str(tmp_path / "teste.db")}
        TConnection.set_database_info("teste", info)
        yield info
        return
    uri = urlsplit(request.getfixturevalue("postgres_uri"))
    # um esquema por teste: isola igual a um banco por teste e é bem mais rápido de criar
    esquema = f"t_{uuid.uuid4().hex}"
    info = {
        "type": "pgsql",
        "host": uri.hostname,
        "port": uri.port,
        "user": uri.username,
        "pass": uri.password or "",
        "name": uri.path.lstrip("/"),
        "opts": {"options": f"-csearch_path={esquema}"},
        # o PostgreSQL do pgserver vem sem a base de fusos: usa o deslocamento de Brasília
        "zone": "<-03>+03",
    }
    admin = request.getfixturevalue("postgres_uri")
    with psycopg.connect(admin, autocommit=True) as conn:
        conn.execute(f"CREATE SCHEMA {esquema}")
    TConnection.set_database_info("teste", info)
    yield info
    with psycopg.connect(admin, autocommit=True) as conn:
        conn.execute(f"DROP SCHEMA {esquema} CASCADE")
