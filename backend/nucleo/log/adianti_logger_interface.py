"""Contrato de quem recebe mensagens de log.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from abc import ABC, abstractmethod


class AdiantiLoggerInterface(ABC):
    @abstractmethod
    def write(self, message: str) -> None: ...
