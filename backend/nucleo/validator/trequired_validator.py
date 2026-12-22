"""Exige preenchimento. Zero e False contam como preenchidos.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.validator.tfield_validator import TFieldValidator


class TRequiredValidator(TFieldValidator):
    def validate(self, label: str, value: Any, parameters: Any = None) -> None:
        if isinstance(value, list | tuple | dict):
            itens = list(value.values()) if isinstance(value, dict) else value
            vazio = not itens or (len(itens) == 1 and _em_branco(itens[0]))
        else:
            vazio = value is None or _em_branco(value)
        if vazio:
            self._recusar("The field ^1 is required", label)


def _em_branco(valor: Any) -> bool:
    return isinstance(valor, str) and not valor.strip()
