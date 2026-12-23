"""Critério: filtros combinados, mais ordem, limite e agrupamento.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import copy
import re
from collections.abc import Mapping
from typing import Any

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError
from nucleo.database.texpression import TExpression
from nucleo.database.tfilter import TFilter

_COLUNA = r'(?:\w+|"\w+")(?:\.(?:\w+|"\w+"))*(?:\s+(?:asc|desc))?'
_ORDEM = re.compile(rf"\s*{_COLUNA}(?:\s*,\s*{_COLUNA})*\s*", re.IGNORECASE)


class TCriteria(TExpression):
    def __init__(self) -> None:
        self._expressions: list[tuple[str, TExpression]] = []
        self._properties: dict[str, Any] = {"order": "", "offset": 0, "direction": "", "group": ""}
        self._case_insensitive = False

    @classmethod
    def create(
        cls, simple_filters: Mapping[str, Any] | None, properties: Mapping[str, Any] | None = None
    ) -> TCriteria:
        """Atalho para filtros de igualdade: `TCriteria.create({"uf": "SC"}, {"order": "nome"})`."""
        criteria = cls()
        for variavel, valor in (simple_filters or {}).items():
            criteria.add(TFilter(variavel, "=", valor))
        for propriedade, valor in (properties or {}).items():
            if valor:
                criteria.set_property(propriedade, valor)
        return criteria

    def clone(self) -> TCriteria:
        novo = copy.copy(self)
        novo._expressions = [(operador, expressao.clone()) for operador, expressao in self._expressions]
        novo._properties = dict(self._properties)
        return novo

    def to_dict(self) -> dict[str, Any]:
        """Para guardar na sessão ou em parâmetro assinado."""
        return {"expressions": self._expressions, "properties": self._properties}

    @classmethod
    def from_dict(cls, dados: dict[str, Any]) -> TCriteria:
        criteria = cls()
        criteria._expressions = list(dados["expressions"])
        criteria._properties = dados["properties"]
        return criteria

    def add(self, expression: TExpression, operator: str = TExpression.AND_OPERATOR) -> None:
        # o operador da primeira expressão é ignorado
        self._expressions.append((operator if self._expressions else "", expression))

    def merge_criteria(self, criteria: TCriteria) -> None:
        for operador, expressao in criteria._expressions:
            self.add(expressao, operador or self.AND_OPERATOR)

    def is_empty(self) -> bool:
        return not self._expressions

    def get_prepared_vars(self) -> dict[str, Any]:
        variaveis: dict[str, Any] = {}
        for _, expressao in self._expressions:
            variaveis.update(expressao.get_prepared_vars())
        return variaveis

    def dump(self, prepared: bool = False) -> str:
        partes: list[str] = []
        for operador, expressao in self._expressions:
            expressao.set_case_insensitive(self._case_insensitive)
            sql = expressao.dump(prepared)
            if sql:  # critério vazio aninhado não deixa operador solto
                partes.append(f"{operador.strip()} {sql}" if partes else sql)
        return f"({' '.join(partes)})" if partes else ""

    def set_property(self, property: str, value: Any) -> None:
        self._properties[property] = value

    def reset_properties(self) -> None:
        for propriedade in ("limit", "order", "offset", "group"):
            self._properties[propriedade] = None

    def set_properties(self, properties: Mapping[str, Any] | None) -> None:
        """Lê order, offset e direction dos parâmetros da requisição.

        O valor vem do navegador e vai para o ORDER BY, então só passa nome de coluna. Para ordenar por
        expressão, use set_property no servidor.
        """
        properties = properties or {}
        if properties.get("order"):
            ordem = str(properties["order"])
            if not _ORDEM.fullmatch(ordem):
                raise NucleoError(f"{AdiantiCoreTranslator.translate('Invalid name')}: {ordem}")
            self._properties["order"] = ordem
        if properties.get("offset"):
            self._properties["offset"] = _inteiro(properties["offset"])
        if properties.get("direction"):
            self._properties["direction"] = properties["direction"]

    def get_property(self, property: str) -> Any:
        return self._properties.get(property)

    def set_case_insensitive(self, value: bool) -> None:
        self._case_insensitive = value

    def get_case_insensitive(self) -> bool:
        return self._case_insensitive


def _inteiro(valor: Any) -> int:
    try:
        return int(valor)
    except (TypeError, ValueError):
        mensagem = AdiantiCoreTranslator.translate("Invalid parameter (^1) in ^2", valor, "offset")
        raise NucleoError(mensagem) from None
