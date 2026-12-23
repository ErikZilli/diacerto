"""Confere se o texto é uma data que existe, na máscara do campo.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Any

from app.lib.util.ApplicationTranslator import _t
from nucleo.core.excecoes import ValidacaoError
from nucleo.validator import TFieldValidator


class TDateValidator(TFieldValidator):
    def validate(self, label: str, value: Any, parameters: Any = None) -> None:
        """`parameters[0]` é a máscara: `dd/mm/yyyy` (padrão), `yyyy-mm-dd`, `dd/mm/yyyy hh:ii`.

        Vazio passa: quem exige é o TRequiredValidator.
        """
        mascara = str(parameters[0]) if parameters else "dd/mm/yyyy"
        if value in (None, ""):
            return
        padrao = re.escape(mascara).replace("yyyy", r"(?P<ano>[0-9]{4})")
        padrao = padrao.replace("mm", "(?P<mes>[0-9]{2})").replace("dd", "(?P<dia>[0-9]{2})")
        padrao = padrao.replace("hh", "(?:[01][0-9]|2[0-3])").replace("ii", "[0-5][0-9]")
        achado = re.fullmatch(padrao.replace("ss", "[0-5][0-9]"), str(value))
        try:
            if achado is None:
                raise ValueError(value)
            date(int(achado["ano"]), int(achado["mes"]), int(achado["dia"]))
        except ValueError:
            raise ValidacaoError(_t("The field ^1 is not a valid date (^2)", label, mascara)) from None
