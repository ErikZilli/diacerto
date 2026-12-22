"""Exige um número.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.validator.comparacao import e_numero
from nucleo.validator.tfield_validator import TFieldValidator


class TNumericValidator(TFieldValidator):
    def validate(self, label: str, value: Any, parameters: Any = None) -> None:
        if not e_numero(value):
            self._recusar("The field ^1 must be numeric", label)
