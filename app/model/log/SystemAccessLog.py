"""Registro de entrada e saída de um usuário.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.database import TRecord


class SystemAccessLog(TRecord):
    TABLENAME = "system_access_log"
    PRIMARYKEY = "id"
    IDPOLICY = "serial"

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        super().__init__(id, call_object_load)
        for coluna in (
            "sessionid",
            "login",
            "login_time",
            "login_year",
            "login_month",
            "login_day",
            "logout_time",
            "impersonated",
            "access_ip",
            "impersonated_by",
        ):
            self.add_attribute(coluna)
