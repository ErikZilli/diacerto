"""Programa liberado direto para um usuário.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.model.log.SystemChangeLogTrait import SystemChangeLogTrait
from nucleo.database import TRecord


class SystemUserProgram(SystemChangeLogTrait, TRecord):
    TABLENAME = "system_user_program"
    PRIMARYKEY = "id"
    IDPOLICY = "max"

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        super().__init__(id, call_object_load)
        for coluna in ("system_user_id", "system_program_id"):
            self.add_attribute(coluna)
