"""Tentativas de entrada recentes, para o bloqueio."""

from __future__ import annotations

from typing import Any

from nucleo.database import TRecord


class SystemLoginAttempt(TRecord):
    TABLENAME = "system_login_attempt"
    PRIMARYKEY = "id"
    IDPOLICY = "max"

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        super().__init__(id, call_object_load)
        for coluna in ("attempts", "expires_at"):
            self.add_attribute(coluna)
