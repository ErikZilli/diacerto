"""Base das expressões de filtro.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class TExpression(ABC):
    AND_OPERATOR = "AND "
    OR_OPERATOR = "OR "

    @abstractmethod
    def dump(self, prepared: bool = False) -> str:
        """SQL da expressão. Preparado, os valores ficam em get_prepared_vars()."""

    @abstractmethod
    def get_prepared_vars(self) -> dict[str, Any]: ...

    @abstractmethod
    def set_case_insensitive(self, value: bool) -> None: ...

    @abstractmethod
    def clone(self) -> TExpression: ...
