"""Fixtures da aplicação do template: os três bancos migrados, cada um no seu arquivo ou esquema."""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import psycopg
import pytest

from app.database.migracoes import BANCOS, migrar
from app.service.auth.repetidas import Repetidas
from app.service.auth.SystemLoginAttemptService import SystemLoginAttemptService
from nucleo.core import AdiantiApplicationLoader
from nucleo.database import TConnection, TTransaction

APP = Path(__file__).resolve().parents[1] / "app"


@pytest.fixture
def bancos_vazios(
    banco: dict[str, Any], tmp_path: Path, request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> Iterator[dict[str, Any]]:
    """Registra permission, communication e log em branco, no tipo de banco da fixture `banco`."""
    monkeypatch.setattr(TConnection, "_cache", {})
    monkeypatch.setattr(SystemLoginAttemptService, "repetidas", Repetidas())
    AdiantiApplicationLoader.set_root(APP)
    esquemas = []
    for nome in BANCOS:
        if banco["type"] == "sqlite":
            TConnection.set_database_info(nome, {**banco, "name": str(tmp_path / f"{nome}.db")})
            continue
        esquema = f"t_{uuid.uuid4().hex}"
        esquemas.append(esquema)
        with psycopg.connect(request.getfixturevalue("postgres_uri"), autocommit=True) as conn:
            conn.execute(f"CREATE SCHEMA {esquema}")
        opcoes = {"options": f"-csearch_path={esquema}"}
        TConnection.set_database_info(nome, {**banco, "opts": opcoes})
    yield banco
    AdiantiApplicationLoader.set_root("app")
    for esquema in esquemas:
        with psycopg.connect(request.getfixturevalue("postgres_uri"), autocommit=True) as conn:
            conn.execute(f"DROP SCHEMA {esquema} CASCADE")


@pytest.fixture
def bancos(bancos_vazios: dict[str, Any]) -> dict[str, Any]:
    for nome in BANCOS:
        with TTransaction.open(nome):
            migrar(nome)
    return bancos_vazios
