"""Papel: libera métodos dentro de um programa.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.model.log.SystemChangeLogTrait import SystemChangeLogTrait
from nucleo.database import TRecord


class SystemRole(SystemChangeLogTrait, TRecord):
    TABLENAME = "system_role"
    PRIMARYKEY = "id"
    IDPOLICY = "serial"

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        super().__init__(id, call_object_load)
        for coluna in ("name", "custom_code"):
            self.add_attribute(coluna)
