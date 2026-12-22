"""Link de recuperação de senha. Guarda só o hash do código."""

from __future__ import annotations

from typing import Any

from nucleo.database import TRecord


class SystemPasswordReset(TRecord):
    TABLENAME = "system_password_reset"
    PRIMARYKEY = "id"
    IDPOLICY = "serial"

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        super().__init__(id, call_object_load)
        for coluna in ("system_user_id", "token_hash", "created_at", "expires_at", "used_at"):
            self.add_attribute(coluna)
