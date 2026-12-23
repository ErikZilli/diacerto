"""Código de acesso ao REST. Guarda só o hash."""

from __future__ import annotations

from typing import Any

from nucleo.database import TRecord


class SystemRestToken(TRecord):
    TABLENAME = "system_rest_token"
    PRIMARYKEY = "id"
    IDPOLICY = "serial"

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        super().__init__(id, call_object_load)
        for coluna in (
            "system_user_id",
            "system_unit_id",
            "token_hash",
            "password_mark",
            "created_at",
            "expires_at",
        ):
            self.add_attribute(coluna)
