"""Limita a quantidade de caracteres.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.util.std_class import to_text
from nucleo.validator.tfield_validator import TFieldValidator


class TMaxLengthValidator(TFieldValidator):
    def validate(self, label: str, value: Any, parameters: Any = None) -> None:
        """`parameters[0]` é o máximo."""
        if len(to_text(value)) > int(parameters[0]):
            self._recusar("The field ^1 can not be greater than ^2 characters", label, parameters[0])
