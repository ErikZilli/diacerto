"""Curtida em uma notícia.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.model.admin.SystemUser import SystemUser
from app.model.apoio import onde
from nucleo.database import TRecord


class SystemPostLike(TRecord):
    TABLENAME = "system_post_like"
    PRIMARYKEY = "id"
    IDPOLICY = "serial"
    CREATEDAT = "created_at"

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        super().__init__(id, call_object_load)
        for coluna in ("system_post_id", "system_user_id", "created_at"):
            self.add_attribute(coluna)

    def get_system_user(self) -> SystemUser | None:
        return SystemUser.find_in_transaction("permission", self.system_user_id)

    def get_system_post(self) -> Any:
        return onde("SystemPost", id=self.system_post_id).first()
