"""Valida um e-mail ou uma lista deles. Vazio passa: quem exige é o TRequiredValidator.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import re
from typing import Any

from nucleo.validator.tfield_validator import TFieldValidator

_EMAIL = re.compile(
    r"(?=.{1,254}$)(?=[^@]{1,64}@)[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+(?:\.[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+)*"
    r"@(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
)


class TEmailValidator(TFieldValidator):
    def validate(self, label: str, value: Any, parameters: Any = None) -> None:
        if isinstance(value, list | tuple):
            for item in value:
                self.validate(label, item, parameters)
        elif value and not _EMAIL.fullmatch(str(value).strip()):
            self._recusar("The field ^1 contains an invalid e-mail", label)
