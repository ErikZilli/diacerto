"""Cache em memória do processo, no lugar do APCu.

Cada processo do servidor tem o seu. Com mais de um worker, use um registro compartilhado (Redis) que
implemente AdiantiRegistryInterface, senão um worker não vê a escrita do outro.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import copy
import threading
from typing import Any

from nucleo.core.adianti_application_config import AdiantiApplicationConfig
from nucleo.registry.adianti_registry_interface import AdiantiRegistryInterface


class TAPCache(AdiantiRegistryInterface):
    _dados: dict[str, Any] = {}
    _trava = threading.Lock()

    @staticmethod
    def _chave(key: str) -> str:
        return f"{AdiantiApplicationConfig.get_application_name()}_{key}"

    @classmethod
    def enabled(cls) -> bool:
        return True

    @classmethod
    def set_value(cls, key: str, value: Any) -> bool:
        with cls._trava:
            cls._dados[cls._chave(key)] = copy.deepcopy(value)
        return True

    @classmethod
    def get_value(cls, key: str) -> Any:
        with cls._trava:
            return copy.deepcopy(cls._dados.get(cls._chave(key)))

    @classmethod
    def del_value(cls, key: str) -> bool:
        with cls._trava:
            return cls._dados.pop(cls._chave(key), None) is not None

    @classmethod
    def clear(cls) -> bool:
        with cls._trava:
            cls._dados.clear()
        return True
