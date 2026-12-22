"""Cache da aplicação, no lugar do APCu.

Guarda na memória do processo por padrão. Com mais de um processo, troque o lugar uma vez, na partida:

    TAPCache.set_backend(MeuBackendRedis(...))

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.core.adianti_application_config import AdiantiApplicationConfig
from nucleo.registry.adianti_registry_interface import AdiantiRegistryInterface
from nucleo.registry.cache_backend import CacheBackend, MemoryCacheBackend
from nucleo.registry.codec import codificar, decodificar


class TAPCache(AdiantiRegistryInterface):
    _backend: CacheBackend = MemoryCacheBackend()

    @classmethod
    def set_backend(cls, backend: CacheBackend) -> None:
        cls._backend = backend

    @classmethod
    def get_backend(cls) -> CacheBackend:
        return cls._backend

    @staticmethod
    def _prefixo() -> str:
        return f"{AdiantiApplicationConfig.get_application_name()}_"

    @classmethod
    def enabled(cls) -> bool:
        return True

    @classmethod
    def set_value(cls, key: str, value: Any) -> bool:
        cls._backend.set(cls._prefixo() + key, codificar(value))
        return True

    @classmethod
    def get_value(cls, key: str) -> Any:
        texto = cls._backend.get(cls._prefixo() + key)
        return None if texto is None else decodificar(texto)

    @classmethod
    def del_value(cls, key: str) -> bool:
        return cls._backend.delete(cls._prefixo() + key)

    @classmethod
    def clear(cls) -> bool:
        """Esvazia só o cache desta aplicação."""
        cls._backend.clear(cls._prefixo())
        return True
