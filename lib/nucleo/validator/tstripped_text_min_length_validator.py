"""Exige um tamanho mínimo de um texto rico, sem contar o HTML.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.validator.texto_sem_html import tamanho_sem_html
from nucleo.validator.tfield_validator import TFieldValidator


class TStrippedTextMinLengthValidator(TFieldValidator):
    def validate(self, label: str, value: Any, parameters: Any = None) -> None:
        if tamanho_sem_html(value) < int(parameters[0]):
            self._recusar("The field ^1 can not be less than ^2 characters", label, parameters[0])
