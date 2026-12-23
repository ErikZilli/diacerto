"""Bloqueios e mudanças de senha e segundo fator."""

from __future__ import annotations

from typing import Any

from nucleo.database import TRecord


class SystemAuthLog(TRecord):
    """`system_user_id` é a conta atingida, vazia se o login não existe; `by_user_id`, quem estava
    na sessão."""

    TABLENAME = "system_auth_log"
    PRIMARYKEY = "id"
    IDPOLICY = "serial"

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        super().__init__(id, call_object_load)
        for coluna in (
            "logdate",
            "log_year",
            "log_month",
            "log_day",
            "event",
            "system_user_id",
            "by_user_id",
            "access_ip",
            "impersonated_by",
            "detail",
        ):
            self.add_attribute(coluna)
