"""Contrato dos registros de chave e valor (sessão, cache).

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class AdiantiRegistryInterface(ABC):
    @classmethod
    @abstractmethod
    def enabled(cls) -> bool: ...

    @classmethod
    @abstractmethod
    def set_value(cls, key: str, value: Any) -> Any: ...

    @classmethod
    @abstractmethod
    def get_value(cls, key: str) -> Any: ...

    @classmethod
    @abstractmethod
    def del_value(cls, key: str) -> Any: ...

    @classmethod
    @abstractmethod
    def clear(cls) -> Any: ...
