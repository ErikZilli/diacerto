"""Registro do que interessa a quem investiga um ataque: bloqueios e mudanças de senha e segundo fator."""

from __future__ import annotations

from datetime import timedelta
from enum import StrEnum
from typing import Any

from app.model.apoio import onde, transacao, usuario_da_sessao
from app.model.log.SystemAuthLog import SystemAuthLog
from app.service.log.acesso import quando, quem_personifica
from nucleo.core.contexto import requisicao_atual
from nucleo.core.relogio import agora
from nucleo.database import TFilter


class AuthEvent(StrEnum):
    LOGIN_BLOCKED = "login_blocked"
    PASSWORD_CHANGED = "password_changed"
    EMAIL_CHANGED = "email_changed"
    TWO_FACTOR_ON = "two_factor_on"
    TWO_FACTOR_OFF = "two_factor_off"
    TABLE_OPENED = "table_opened"
    TOKEN_CREATED = "token_created"
    TOKEN_REVOKED = "token_revoked"


class SystemAuthLogService:
    @staticmethod
    def register(event: AuthEvent, user_id: Any, detail: str | None = None) -> None:
        with transacao("log"):
            SystemAuthLog.create(
                {
                    **quando(),
                    "event": event.value,
                    "system_user_id": user_id,
                    "by_user_id": usuario_da_sessao(),
                    "access_ip": requisicao_atual().ip or None,
                    "impersonated_by": quem_personifica(),
                    "detail": detail,
                }
            )

    @classmethod
    def register_block(cls, user_id: Any, minutes: int) -> None:
        """Uma linha por conta e endereço em cada período de bloqueio: quem insiste não enche o banco."""
        desde = (agora() - timedelta(minutes=minutes)).strftime("%Y-%m-%d %H:%M:%S")
        with transacao("log"):
            repetido = onde(SystemAuthLog, event=AuthEvent.LOGIN_BLOCKED.value)
            repetido.add_filter(TFilter("logdate", ">", desde))
            for coluna, valor in (("system_user_id", user_id), ("access_ip", requisicao_atual().ip or None)):
                repetido.add_filter(TFilter(coluna, "IS" if valor is None else "=", valor, literal=True))
            if repetido.count() == 0:
                cls.register(AuthEvent.LOGIN_BLOCKED, user_id)
