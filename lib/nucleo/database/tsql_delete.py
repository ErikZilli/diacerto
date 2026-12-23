"""Comando DELETE.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from nucleo.database.tsql_statement import TSqlStatement


class TSqlDelete(TSqlStatement):
    def get_instruction(self, prepared: bool = False) -> str:
        return f"DELETE FROM {self._entity}{self._where(prepared)}"
