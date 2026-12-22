"""Exige que todos os itens da lista estejam preenchidos.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.validator.tfield_validator import TFieldValidator
from nucleo.validator.trequired_validator import TRequiredValidator


class TRequiredListValidator(TFieldValidator):
    def validate(self, label: str, value: Any, parameters: Any = None) -> None:
        for item in value or ():
            TRequiredValidator().validate(label, item)
