"""Operações diretas em tabelas: criar, alterar, copiar, importar e exportar.

Nome de tabela, de coluna e tipo entram crus no SQL: devem vir do programador, nunca do usuário.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import csv
import re
import sqlite3
from collections.abc import Callable, Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError
from nucleo.database.driver import Connection, Parametros, Result
from nucleo.database.tcriteria import TCriteria
from nucleo.database.tsql_delete import TSqlDelete
from nucleo.database.tsql_insert import TSqlInsert
from nucleo.database.tsql_multi_insert import TSqlMultiInsert
from nucleo.database.tsql_select import TSqlSelect
from nucleo.database.tsql_update import TSqlUpdate
from nucleo.database.ttransaction import TTransaction

_t = AdiantiCoreTranslator.translate
_NOME = re.compile(r"[a-zA-Z_][a-zA-Z0-9_]*")
_CONTROLE = re.compile(r"[\x00-\x1f\x7f]")

# Cada item: [coluna de origem ou "VAL:fixo", coluna de destino, função (valor, linha) opcional]
Mapa = Sequence[Sequence[Any]]


class TDatabase:
    @staticmethod
    def create_database(conn: Connection, name: str, owner: str | None = None) -> None:
        """No PostgreSQL, a conexão precisa ser aberta com TTransaction.open_fake."""
        for nome in (name, owner):
            if nome and not _NOME.fullmatch(nome):
                raise NucleoError(f"{_t('Invalid name')}: {nome}")
        if conn.driver == "pgsql":
            conn.exec(f'CREATE DATABASE "{name}"')
            if owner:
                conn.exec(f'ALTER DATABASE "{name}" OWNER TO "{owner}"')
            return
        pasta = Path("app/database")
        if not pasta.is_dir():
            raise NucleoError(f"{_t('Permission denied')}: {pasta}")
        nova = sqlite3.connect(pasta / f"{name}.db")
        nova.execute("VACUUM")  # sem nenhum comando o arquivo ficaria vazio
        nova.close()

    @staticmethod
    def drop_table(conn: Connection, table: str, ifexists: bool = False) -> Result:
        return TDatabase.execute(conn, f"DROP TABLE {'IF EXISTS ' if ifexists else ''}{table}")

    @staticmethod
    def create_table(conn: Connection, table: str, columns: Mapping[str, str]) -> Result:
        colunas = ", ".join(f"{coluna} {tipo}" for coluna, tipo in columns.items())
        return TDatabase.execute(conn, f"CREATE TABLE {table} ({colunas})")

    @staticmethod
    def drop_column(conn: Connection, table: str, column: str) -> Result:
        return TDatabase.execute(conn, f"ALTER TABLE {table} DROP COLUMN {column}")

    @staticmethod
    def add_column(conn: Connection, table: str, column: str, type: str, options: str = "") -> Result:
        return TDatabase.execute(conn, f"ALTER TABLE {table} ADD {column} {type} {options}".rstrip())

    @staticmethod
    def insert_data(
        conn: Connection, table: str, values: Mapping[str, Any], avoid_criteria: TCriteria | None = None
    ) -> Result | None:
        """Insere, a não ser que já exista linha que atenda a `avoid_criteria`."""
        if avoid_criteria is not None and TDatabase.count_data(conn, table, avoid_criteria) > 0:
            return None
        sql = TSqlInsert()
        sql.set_entity(table)
        for coluna, valor in values.items():
            sql.set_row_data(coluna, valor)
        return sql.execute(conn)

    @staticmethod
    def update_data(
        conn: Connection, table: str, values: Mapping[str, Any], criteria: TCriteria | None = None
    ) -> Result | None:
        """O valor é sempre dado. Para gravar uma expressão SQL, monte um TSqlUpdate."""
        sql = TSqlUpdate()
        sql.set_entity(table)
        if criteria is not None:
            sql.set_criteria(criteria)
        for coluna, valor in values.items():
            sql.set_row_data(coluna, valor, literal=True)
        return sql.execute(conn)

    @staticmethod
    def clear_data(conn: Connection, table: str, criteria: TCriteria | None = None) -> Result | None:
        """Apaga as linhas do critério. Sem critério, apaga todas."""
        sql = TSqlDelete()
        sql.set_entity(table)
        if criteria is not None:
            sql.set_criteria(criteria)
        return sql.execute(conn)

    @staticmethod
    def execute(conn: Connection, query: str) -> Result:
        TTransaction.log(query)
        return conn.query(query)

    @staticmethod
    def batch_execute(conn: Connection, statements: Iterable[str]) -> None:
        for comando in statements:
            if comando:
                conn.exec(comando)

    @staticmethod
    def get_data(
        conn: Connection,
        query: str,
        mapping: Mapa | None = None,
        prepared_values: Parametros = None,
        action: Callable[[dict[str, Any]], Any] | None = None,
    ) -> list[dict[str, Any]] | None:
        """Linhas da consulta. Com `action`, chama a função a cada linha e não acumula nada."""
        dados = []
        for linha in conn.prepare(query).execute(prepared_values):
            valores = _mapear(linha, mapping) if mapping else linha
            if action is not None:
                action(valores)
            else:
                dados.append(valores)
        return None if action is not None else dados

    @staticmethod
    def _consulta(table: str, criteria: TCriteria | None, *colunas: str) -> TSqlSelect:
        sql = TSqlSelect()
        sql.set_entity(table)
        for coluna in colunas:
            sql.add_column(coluna)
        if criteria is not None:
            sql.set_criteria(criteria)
        return sql

    @staticmethod
    def get_row_data(
        conn: Connection, table: str, criteria: TCriteria | None = None
    ) -> dict[str, Any] | None:
        """Primeira linha do critério."""
        criterio = criteria.clone() if criteria is not None else TCriteria()
        criterio.set_property("limit", 1)
        resultado = TDatabase._consulta(table, criterio, "*").execute(conn)
        return resultado.fetch() if resultado is not None else None

    @staticmethod
    def count_data(conn: Connection, table: str, criteria: TCriteria | None = None) -> int:
        resultado = TDatabase._consulta(table, criteria, "count(*)").execute(conn)
        return int(resultado.fetch_column() or 0) if resultado is not None else 0

    @staticmethod
    def copy_data(
        source_conn: Connection,
        target_conn: Connection,
        source_table: str,
        target_table: str,
        mapping: Mapa,
        criteria: TCriteria | None = None,
        bulk_inserts: int = 1,
        auto_commit: int = 0,
    ) -> None:
        """Copia entre tabelas, até de bancos diferentes. `auto_commit` grava a cada N linhas."""
        linhas = TDatabase._consulta(source_table, criteria, *_colunas_de_origem(mapping)).execute(
            source_conn
        )
        _inserir_em_lotes(linhas or (), target_conn, target_table, mapping, bulk_inserts, auto_commit)

    @staticmethod
    def copy_query(
        source_conn: Connection,
        target_conn: Connection,
        query: str,
        target_table: str,
        mapping: Mapa,
        prepared_values: Parametros = None,
        bulk_inserts: int = 1,
        auto_commit: int = 0,
    ) -> None:
        linhas = source_conn.prepare(query).execute(prepared_values)
        _inserir_em_lotes(linhas, target_conn, target_table, mapping, bulk_inserts, auto_commit)

    @staticmethod
    def import_from_file(
        filename: str | Path,
        target_conn: Connection,
        target_table: str,
        mapping: Mapa,
        separator: str = ",",
        bulk_inserts: int = 1,
    ) -> None:
        """Importa CSV em UTF-8 com cabeçalho."""
        try:
            arquivo = Path(filename).open(encoding="utf-8-sig", newline="")
        except FileNotFoundError:
            raise NucleoError(f"{_t('File not found')}: {filename}") from None
        except OSError:
            raise NucleoError(f"{_t('Permission denied')}: {filename}") from None
        with arquivo:
            linhas = csv.DictReader(arquivo, delimiter=separator)
            _inserir_em_lotes(linhas, target_conn, target_table, mapping, bulk_inserts, 0)

    @staticmethod
    def export_to_file(
        source_conn: Connection,
        source_table: str,
        filename: str | Path,
        mapping: Mapa,
        criteria: TCriteria | None = None,
        separator: str = ",",
    ) -> None:
        """Exporta CSV em UTF-8 com cabeçalho."""
        linhas = TDatabase._consulta(source_table, criteria, *_colunas_de_origem(mapping)).execute(
            source_conn
        )
        try:
            arquivo = Path(filename).open("w", encoding="utf-8", newline="")
        except OSError:
            raise NucleoError(f"{_t('Permission denied')}: {filename}") from None
        with arquivo:
            escritor = csv.writer(arquivo, delimiter=separator, lineterminator="\n")
            escritor.writerow([item[1] for item in mapping])
            for linha in linhas or ():
                escritor.writerow(_mapear(linha, mapping).values())


def _colunas_de_origem(mapping: Mapa) -> list[str]:
    return [item[0] for item in mapping if item[0] and not str(item[0]).startswith("VAL:")]


def _mapear(linha: Mapping[str, Any], mapping: Mapa) -> dict[str, Any]:
    return {item[1]: _transformar(linha, item) for item in mapping}


def _transformar(linha: Mapping[str, Any], item: Sequence[Any]) -> Any:
    coluna = str(item[0])
    valor = coluna[4:] if coluna.startswith("VAL:") else linha[coluna]
    if isinstance(valor, str):
        valor = _CONTROLE.sub("", valor)
    funcao = item[2] if len(item) > 2 else None
    return funcao(valor, linha) if callable(funcao) else valor


def _inserir_em_lotes(
    linhas: Iterable[Mapping[str, Any]],
    conn: Connection,
    tabela: str,
    mapping: Mapa,
    tamanho: int,
    auto_commit: int,
) -> None:
    def novo() -> TSqlMultiInsert:
        sql = TSqlMultiInsert()
        sql.set_entity(tabela)
        return sql

    lote, no_lote, sem_commit = novo(), 0, 0
    for linha in linhas:
        lote.add_row_values(_mapear(linha, mapping))
        no_lote += 1
        sem_commit += 1
        if no_lote >= tamanho:
            lote.execute(conn)
            lote, no_lote = novo(), 0
            if auto_commit and sem_commit >= auto_commit and conn.em_transacao:
                conn.commit()
                conn.begin_transaction()
                TTransaction.log("COMMIT")
                sem_commit = 0
    lote.execute(conn)
