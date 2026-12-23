"""Filtro simples: variável, operador e valor.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import copy
import re
from typing import Any

from nucleo.database.texpression import TExpression
from nucleo.database.tsql_statement import TSqlStatement
from nucleo.database.valores import emitir, resolver_sessao, sql_cru


class TFilter(TExpression):
    def __init__(
        self,
        variable: str,
        operator: str,
        value: Any,
        value2: Any = None,
        *,
        literal: bool = False,
        escape: str | None = None,
    ) -> None:
        """`literal=True` trata o valor sempre como dado, mesmo que comece com (SELECT ou NOESC:.

        `escape` é a letra que, no LIKE, faz o `%` ou o `_` seguinte valer como texto.
        """
        if escape is not None and (len(escape) != 1 or escape in "'\\"):
            raise ValueError("escape")
        self._variable = variable
        self._operator = operator
        self._value = value
        self._value2 = value2
        self._literal = literal
        self._escape = escape
        self._prepared_vars: dict[str, Any] = {}
        self._case_insensitive = False

    def clone(self) -> TFilter:
        return copy.copy(self)

    def to_dict(self) -> dict[str, Any]:
        """Para guardar na sessão ou em parâmetro assinado."""
        return {
            "variable": self._variable,
            "operator": self._operator,
            "value": self._value,
            "value2": self._value2,
            "literal": self._literal,
            "escape": self._escape,
        }

    @classmethod
    def from_dict(cls, dados: dict[str, Any]) -> TFilter:
        return cls(
            dados["variable"],
            dados["operator"],
            dados["value"],
            dados["value2"],
            literal=dados["literal"],
            escape=dados.get("escape"),
        )

    def _transformar(self, valor: Any, prepared: bool) -> str:
        if isinstance(valor, TSqlStatement):
            instrucao = valor.get_instruction(prepared)
            if prepared:
                self._prepared_vars.update(valor.get_prepared_vars())
            return f"({instrucao})"
        if isinstance(valor, list | tuple | set | frozenset | range):
            itens = [emitir(item, prepared, self._prepared_vars) for item in valor if item is not None]
            return f"({','.join(itens)})"
        if not self._literal:
            cru = sql_cru(valor, prepared, self._prepared_vars)
            if cru is not None:
                return cru
            valor = resolver_sessao(valor)
        return emitir(valor, prepared, self._prepared_vars)

    def get_prepared_vars(self) -> dict[str, Any]:
        return self._prepared_vars

    def dump(self, prepared: bool = False) -> str:
        self._prepared_vars = {}
        valor = self._transformar(self._value, prepared)
        if self._value2 is not None:
            valor2 = self._transformar(self._value2, prepared)
            return f"{self._variable} {self._operator} {valor} AND {valor2}"
        if valor == "()":  # lista vazia: IN () é erro de sintaxe no PostgreSQL
            return "1 = 1" if "not" in self._operator.lower() else "1 = 0"
        variavel, operador = self._variable, self._operator
        if self._case_insensitive and "like" in operador.lower():
            variavel, valor = f"UPPER({variavel})", f"UPPER({valor})"
            operador = re.sub("ilike", "LIKE", operador, flags=re.IGNORECASE)
        escape = f" ESCAPE '{self._escape}'" if self._escape else ""
        return f"{variavel} {operador} {valor}{escape}"

    def set_case_insensitive(self, value: bool) -> None:
        self._case_insensitive = value

    def get_case_insensitive(self) -> bool:
        return self._case_insensitive
