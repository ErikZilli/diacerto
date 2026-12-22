"""Comando SELECT, para SQLite e PostgreSQL.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from nucleo.database.tsql_statement import TSqlStatement


class TSqlSelect(TSqlStatement):
    def __init__(self) -> None:
        super().__init__()
        self._columns: list[str] = []

    def add_column(self, column: str) -> None:
        self._columns.append(column)

    def get_instruction(self, prepared: bool = False) -> str:
        from nucleo.database.ttransaction import TTransaction

        sql = f"SELECT {','.join(self._columns)} FROM {self._entity}{self._where(prepared)}"
        if self._criteria is None:
            return sql
        grupo = self._criteria.get_property("group")
        ordem = self._criteria.get_property("order")
        direcao = str(self._criteria.get_property("direction") or "").lower()
        limite = int(self._criteria.get_property("limit") or 0)
        inicio = int(self._criteria.get_property("offset") or 0)
        if grupo:
            sql += f" GROUP BY {grupo if isinstance(grupo, str) else ','.join(grupo)}"
        if ordem:
            sql += f" ORDER BY {ordem}" + (f" {direcao}" if direcao in ("asc", "desc") else "")
        if limite:
            sql += f" LIMIT {limite}"
        elif inicio and getattr(TTransaction.get(), "driver", "") == "sqlite":
            sql += " LIMIT -1"  # o SQLite não aceita OFFSET sozinho
        if inicio:
            sql += f" OFFSET {inicio}"
        return sql
