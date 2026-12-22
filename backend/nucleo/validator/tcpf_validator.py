"""Valida CPF, com ou sem pontuação.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import re
from typing import Any

from nucleo.validator.tfield_validator import TFieldValidator


class TCPFValidator(TFieldValidator):
    def validate(self, label: str, value: Any, parameters: Any = None) -> None:
        cpf = re.sub(r"[^0-9]", "", str(value or ""))
        if len(cpf) != 11 or len(set(cpf)) == 1 or cpf == "12345678909" or cpf[9:] != _digitos(cpf[:9]):
            self._recusar("The field ^1 has not a valid CPF", label)


def _digitos(base: str) -> str:
    for _ in range(2):
        soma = sum(int(numero) * peso for numero, peso in zip(base, range(len(base) + 1, 1, -1), strict=True))
        resto = soma % 11
        base += str(11 - resto if resto > 1 else 0)
    return base[-2:]
