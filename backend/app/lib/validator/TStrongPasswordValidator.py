"""Exige senha com maiúscula, minúscula, número e caractere especial.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import re
from typing import Any

from app.lib.util.ApplicationTranslator import _t
from nucleo.core.excecoes import ValidacaoError
from nucleo.validator import TFieldValidator

_EXIGIDOS = (r"[A-Z]", r"[a-z]", r"[0-9]", r"[^A-Za-z0-9_]")


class TStrongPasswordValidator(TFieldValidator):
    def validate(self, label: str, value: Any, parameters: Any = None) -> None:
        """Vazio passa: quem exige é o TRequiredValidator."""
        senha = str(value or "")
        if senha and (len(senha) < 6 or not all(re.search(exigido, senha) for exigido in _EXIGIDOS)):
            raise ValidacaoError(
                _t(
                    "Password should be at least 6 characters and include at least one upper case letter, "
                    "one lower case letter, one number, and one special character"
                )
            )
