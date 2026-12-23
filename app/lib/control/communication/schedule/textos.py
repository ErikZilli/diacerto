"""Nomes dos tipos de agendamento e dos dias da semana.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from app.lib.util.ApplicationTranslator import _t


def tipos() -> dict[str, str]:
    return {
        "M": _t("Once a month"),
        "W": _t("Once a week"),
        "D": _t("Once a day"),
        "H": _t("Once an hour"),
        "F": _t("Each five minutes"),
    }


def dias_da_semana() -> dict[str, str]:
    """1 é domingo."""
    return {
        "1": _t("Sunday"),
        "2": _t("Monday"),
        "3": _t("Tuesday"),
        "4": _t("Wednesday"),
        "5": _t("Thursday"),
        "6": _t("Friday"),
        "7": _t("Saturday"),
    }
