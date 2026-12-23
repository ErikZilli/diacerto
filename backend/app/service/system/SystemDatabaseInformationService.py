"""Que bancos, tabelas e colunas existem. Só leitura, e só com nome que veio do próprio banco.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from pathlib import Path

from nucleo.database import TConnection, TTransaction

_CONFIG = Path(__file__).resolve().parents[2] / "config"
# a configuração do sistema (com o seed), o modelo para copiar e o desvio para o banco da unidade
_NAO_SAO_BANCOS = ("application", "sample", "unit_database")


class SystemDatabaseInformationService:
    @staticmethod
    def get_databases() -> dict[str, str]:
        """`{nome: tipo}` de cada banco em `app/config`."""
        bancos = {}
        for arquivo in sorted(_CONFIG.glob("*.toml")):
            if arquivo.stem in _NAO_SAO_BANCOS:
                continue
            tipo = (TConnection.get_database_info(arquivo.stem) or {}).get("type")
            if tipo:
                bancos[arquivo.stem] = str(tipo)
        return bancos

    @staticmethod
    def get_database_tables(database: str) -> list[str]:
        with TTransaction.open(database) as conn:
            if conn.driver == "pgsql":
                sql = (
                    "SELECT table_name AS nome FROM information_schema.tables"
                    " WHERE table_schema = current_schema() AND table_type = 'BASE TABLE' ORDER BY 1"
                )
            else:
                sql = (
                    "SELECT name AS nome FROM sqlite_master"
                    " WHERE type = 'table' AND name NOT LIKE 'sqlite%' ORDER BY 1"
                )
            return [str(linha["nome"]) for linha in conn.query(sql)]

    @staticmethod
    def get_table_columns(database: str, table: str) -> list[str]:
        with TTransaction.open(database) as conn:
            if conn.driver == "pgsql":
                sql = (
                    "SELECT column_name AS nome FROM information_schema.columns"
                    " WHERE table_schema = current_schema() AND table_name = ? ORDER BY ordinal_position"
                )
            else:
                sql = "SELECT name AS nome FROM pragma_table_info(?) ORDER BY cid"
            return [str(linha["nome"]) for linha in conn.prepare(sql).execute([table])]
