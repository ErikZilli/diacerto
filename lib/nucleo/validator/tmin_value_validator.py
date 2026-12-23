"""Exige um valor mínimo.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.validator.comparacao import comparar
from nucleo.validator.tfield_validator import TFieldValidator


class TMinValueValidator(TFieldValidator):
    def validate(self, label: str, value: Any, parameters: Any = None) -> None:
        """`parameters[0]` é o limite, que também é aceito."""
        if comparar(value, parameters[0]) < 0:
            self._recusar("The field ^1 can not be less than ^2", label, parameters[0])
