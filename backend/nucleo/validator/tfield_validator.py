"""Base dos validadores de campo.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import ValidacaoError


class TFieldValidator(ABC):
    @abstractmethod
    def validate(self, label: str, value: Any, parameters: Any = None) -> None:
        """Lança ValidacaoError se `value` não servir. `label` é o nome do campo para o usuário."""

    @staticmethod
    def _recusar(mensagem: str, *parametros: Any) -> None:
        raise ValidacaoError(AdiantiCoreTranslator.translate(mensagem, *parametros))
