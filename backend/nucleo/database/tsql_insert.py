"""Comando INSERT.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.database.tcriteria import TCriteria
from nucleo.database.tsql_statement import TSqlStatement, literal_para_log
from nucleo.database.valores import conferir_coluna, emitir
from nucleo.util.std_class import is_scalar


class TSqlInsert(TSqlStatement):
    def __init__(self) -> None:
        super().__init__()
        self._column_values: dict[str, Any] = {}

    def set_row_data(self, column: str, value: Any) -> None:
        """Valor que não é escalar (lista, objeto) é ignorado. Texto vazio vira NULL."""
        if value is None or is_scalar(value):
            self._column_values[conferir_coluna(column)] = None if value == "" else value

    def unset_row_data(self, column: str) -> None:
        self._column_values.pop(column, None)

    def set_criteria(self, criteria: TCriteria) -> None:
        self._recusar_criterio()

    def get_instruction(self, prepared: bool = False) -> str:
        self._prepared_vars = {}
        return self._montar(
            {c: emitir(v, prepared, self._prepared_vars) for c, v in self._column_values.items()}
        )

    def get_log_instruction(self) -> str:
        return self._montar({c: literal_para_log(c, v) for c, v in self._column_values.items()})

    def _montar(self, valores: dict[str, str]) -> str:
        if not valores:
            return f"INSERT INTO {self._entity} DEFAULT VALUES"
        return f"INSERT INTO {self._entity} ({', '.join(valores)}) VALUES ({', '.join(valores.values())})"
