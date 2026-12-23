"""Abre conexões a partir de app/config/<nome>.toml.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import re
import tomllib
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.ambiente import expandir_ambiente
from nucleo.core.excecoes import NucleoError
from nucleo.core.relogio import fuso_atual
from nucleo.database.driver import Connection, conectar_pgsql, conectar_sqlite

_NOME = re.compile(r"[\w-]+")


class TConnection:
    _config_path: Path | None = None
    _cache: dict[str, dict[str, Any]] = {}

    @classmethod
    def open(cls, database: str) -> Connection:
        info = cls.get_database_info(database)
        if not info:
            mensagem = AdiantiCoreTranslator.translate("Database not found")
            raise NucleoError(f"{mensagem}: '{database}.toml'")
        return cls.open_array(info)

    @classmethod
    def set_config_path(cls, path: str | Path | None) -> None:
        cls._config_path = Path(path) if path else None

    @staticmethod
    def open_array(db: Mapping[str, Any]) -> Connection:
        """Chaves aceitas: type, name, host, port, user, pass, char, zone, opts, fkey, flow, fupp, init."""
        tipo = str(db.get("type") or "").lower()
        caixa: Callable[[str], str] | None = None
        if _ligado(db.get("flow")):
            caixa = str.lower
        elif _ligado(db.get("fupp")):
            caixa = str.upper

        if tipo == "sqlite":
            conexao = conectar_sqlite(str(db.get("name") or ""), _ligado(db.get("fkey", "1")), caixa)
        elif tipo == "pgsql":
            opcoes = {
                "host": db.get("host"),
                "port": db.get("port") or 5432,
                "dbname": db.get("name"),
                "user": db.get("user"),
                "password": db.get("pass"),
                "client_encoding": db.get("char"),
                **(db.get("opts") or {}),
            }
            conexao = conectar_pgsql(opcoes, db.get("zone") or fuso_atual(), caixa)
        else:
            raise NucleoError(f"{AdiantiCoreTranslator.translate('Driver not found')}: {tipo}")
        if db.get("init"):
            try:
                conexao.query(db["init"])
            except Exception:
                conexao.close()
                raise
        return conexao

    @classmethod
    def get_database_info(cls, database: str) -> dict[str, Any] | None:
        """Configuração do banco (cópia), ou None se não houver arquivo.

        Com a chave `session`, vale a conexão que tem o nome guardado nela: é o banco da unidade.
        """
        info = cls._read(database)
        if info is None or "session" not in info:
            return info
        from nucleo.registry.tsession import TSession

        escolhida = cls._read(str(TSession.get_value(info["session"]) or ""))
        return escolhida if escolhida and "session" not in escolhida else None

    @classmethod
    def _read(cls, database: str) -> dict[str, Any] | None:
        if database in cls._cache:
            return dict(cls._cache[database])
        if not _NOME.fullmatch(database or ""):
            raise NucleoError(f"{AdiantiCoreTranslator.translate('Invalid name')}: {database}")
        arquivo = (cls._config_path or Path("app/config")) / f"{database}.toml"
        if not arquivo.is_file():
            return None
        info = expandir_ambiente(tomllib.loads(arquivo.read_text("utf-8")))
        info["file"] = database
        cls._cache[database] = info
        return dict(info)

    @classmethod
    def set_database_info(cls, database: str, info: Mapping[str, Any]) -> None:
        cls._cache[database] = {"file": database, **info}


def _ligado(valor: Any) -> bool:
    return valor is True or str(valor) == "1"
