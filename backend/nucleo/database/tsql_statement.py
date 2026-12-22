"""Base dos comandos SQL.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError
from nucleo.database.valores import literal

if TYPE_CHECKING:
    from nucleo.database.driver import Connection, Result
    from nucleo.database.tcriteria import TCriteria

_COLUNA_SECRETA = re.compile(r"pass|senha|secret|token|api_?key", re.IGNORECASE)


class TSqlStatement(ABC):
    def __init__(self) -> None:
        self._entity = ""
        self._criteria: TCriteria | None = None
        self._prepared_vars: dict[str, Any] = {}

    def set_entity(self, entity: str) -> None:
        self._entity = entity

    def get_entity(self) -> str:
        return self._entity

    def set_criteria(self, criteria: TCriteria) -> None:
        self._criteria = criteria

    def get_prepared_vars(self) -> dict[str, Any]:
        """Valores da última instrução preparada: os das colunas e os do critério."""
        do_criterio = self._criteria.get_prepared_vars() if self._criteria else {}
        return {**self._prepared_vars, **do_criterio}

    @abstractmethod
    def get_instruction(self, prepared: bool = False) -> str:
        """SQL do comando. Vazio quando não há o que executar."""

    def get_log_instruction(self) -> str:
        """SQL com os valores escritos, para o log."""
        return self.get_instruction()

    def execute(self, conn: Connection, sufixo: str = "") -> Result | None:
        """Registra no log e executa, sempre com parâmetros preparados."""
        from nucleo.database.ttransaction import TTransaction

        TTransaction.log(self.get_log_instruction())
        instrucao = self.get_instruction(True)
        if not instrucao:
            return None
        return conn.prepare(instrucao + sufixo).execute(self.get_prepared_vars())

    def _where(self, prepared: bool) -> str:
        from nucleo.database.ttransaction import TTransaction

        if self._criteria is None:
            return ""
        if TTransaction.get_database_info().get("case") == "insensitive":
            self._criteria.set_case_insensitive(True)
        expressao = self._criteria.dump(prepared)
        return f" WHERE {expressao}" if expressao else ""

    def _recusar_criterio(self) -> None:
        raise NucleoError(
            AdiantiCoreTranslator.translate("Method ^1 not found", f"{type(self).__name__}.set_criteria")
        )


def literal_para_log(coluna: str, valor: Any) -> str:
    """Senha e token não vão para o log."""
    return "'[REDACTED]'" if valor and _COLUNA_SECRETA.search(coluna) else literal(valor)
