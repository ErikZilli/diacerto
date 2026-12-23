"""Valida CNPJ, numérico ou alfanumérico, com ou sem pontuação.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import re
from typing import Any

from nucleo.validator.tfield_validator import TFieldValidator

_PESOS = (6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)


class TCNPJValidator(TFieldValidator):
    def validate(self, label: str, value: Any, parameters: Any = None) -> None:
        cnpj = re.sub(r"[^A-Z0-9]", "", str(value or "").upper())
        valido = re.fullmatch(r"[A-Z0-9]{12}[0-9]{2}", cnpj) and len(set(cnpj)) > 1
        if not valido or cnpj[12:] != _digitos(cnpj[:12]):
            self._recusar("The field ^1 has not a valid CNPJ", label)


def _digitos(base: str) -> str:
    for _ in range(2):
        pesos = _PESOS[-len(base) :]
        soma = sum((ord(letra) - ord("0")) * peso for letra, peso in zip(base, pesos, strict=True))
        resto = soma % 11
        base += str(0 if resto < 2 else 11 - resto)
    return base[-2:]
