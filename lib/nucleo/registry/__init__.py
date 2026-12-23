"""Registros: sessão e cache."""

from nucleo.registry.adianti_registry_interface import AdiantiRegistryInterface
from nucleo.registry.cache_backend import CacheBackend, MemoryCacheBackend
from nucleo.registry.session_handler import FileSessionHandler, MemorySessionHandler, SessionHandler
from nucleo.registry.tapcache import TAPCache
from nucleo.registry.tsession import TSession

__all__ = [
    "AdiantiRegistryInterface",
    "CacheBackend",
    "FileSessionHandler",
    "MemoryCacheBackend",
    "MemorySessionHandler",
    "SessionHandler",
    "TAPCache",
    "TSession",
]
