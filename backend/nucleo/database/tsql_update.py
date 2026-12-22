"""Comando UPDATE.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.database.tsql_statement import TSqlStatement, literal_para_log
from nucleo.database.valores import conferir_coluna, emitir, sql_cru
from nucleo.util.std_class import is_scalar


class TSqlUpdate(TSqlStatement):
    def __init__(self) -> None:
        super().__init__()
        self._column_values: dict[str, tuple[Any, bool]] = {}

    def set_row_data(self, column: str, value: Any, *, literal: bool = False) -> None:
        """`(SELECT ...` e `NOESC:...` entram como SQL, a não ser com `literal=True`."""
        if value is None or is_scalar(value):
            self._column_values[conferir_coluna(column)] = (None if value == "" else value, literal)

    def unset_row_data(self, column: str) -> None:
        self._column_values.pop(column, None)

    def get_instruction(self, prepared: bool = False) -> str:
        self._prepared_vars = {}
        return self._montar(prepared, para_log=False)

    def get_log_instruction(self) -> str:
        return self._montar(prepared=False, para_log=True)

    def _montar(self, prepared: bool, para_log: bool) -> str:
        if not self._column_values:
            return ""
        partes = []
        for coluna, (valor, e_literal) in self._column_values.items():
            sql = None if e_literal else sql_cru(valor, prepared, self._prepared_vars)
            if sql is None:
                sql = (
                    literal_para_log(coluna, valor)
                    if para_log
                    else emitir(valor, prepared, self._prepared_vars)
                )
            partes.append(f"{coluna} = {sql}")
        return f"UPDATE {self._entity} SET {', '.join(partes)}{self._where(prepared)}"
