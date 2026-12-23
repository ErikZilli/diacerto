"""Comando INSERT com várias linhas.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from nucleo.database.tcriteria import TCriteria
from nucleo.database.tsql_statement import TSqlStatement, literal_para_log
from nucleo.database.valores import conferir_coluna, emitir


class TSqlMultiInsert(TSqlStatement):
    def __init__(self) -> None:
        super().__init__()
        self._rows: list[dict[str, Any]] = []

    def add_row_values(self, row: Mapping[str, Any]) -> None:
        """As colunas são as da primeira linha; as demais são lidas pelo nome."""
        if not self._rows:
            for coluna in row:
                conferir_coluna(coluna)
        self._rows.append({coluna: None if valor == "" else valor for coluna, valor in row.items()})

    def set_criteria(self, criteria: TCriteria) -> None:
        self._recusar_criterio()

    def get_instruction(self, prepared: bool = False) -> str:
        self._prepared_vars = {}
        return self._montar(lambda _, valor: emitir(valor, prepared, self._prepared_vars))

    def get_log_instruction(self) -> str:
        return self._montar(literal_para_log)

    def _montar(self, escrever: Any) -> str:
        if not self._rows:
            return ""
        colunas = list(self._rows[0])
        linhas = [f"({','.join(escrever(c, linha[c]) for c in colunas)})" for linha in self._rows]
        return f"INSERT INTO {self._entity} ({','.join(colunas)}) VALUES {','.join(linhas)}"
