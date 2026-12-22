"""Onde o TAPCache guarda os dados. Para usar Redis, implemente CacheBackend e chame TAPCache.set_backend."""

from __future__ import annotations

import threading
from typing import Protocol


class CacheBackend(Protocol):
    """Guarda texto por chave. Os métodos têm o formato do Redis: GET, SET, DEL e busca por prefixo."""

    def get(self, key: str) -> str | None: ...

    def set(self, key: str, value: str) -> None: ...

    def delete(self, key: str) -> bool: ...

    def clear(self, prefix: str) -> None: ...


class MemoryCacheBackend:
    """Memória do processo. Com mais de um processo, um não vê a escrita do outro."""

    def __init__(self) -> None:
        self._dados: dict[str, str] = {}
        self._trava = threading.Lock()

    def get(self, key: str) -> str | None:
        with self._trava:
            return self._dados.get(key)

    def set(self, key: str, value: str) -> None:
        with self._trava:
            self._dados[key] = value

    def delete(self, key: str) -> bool:
        with self._trava:
            return self._dados.pop(key, None) is not None

    def clear(self, prefix: str) -> None:
        with self._trava:
            for chave in [c for c in self._dados if c.startswith(prefix)]:
                del self._dados[chave]
