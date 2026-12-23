"""Envia os avisos de acesso que estão na fila. Agende em Agendamentos."""

from __future__ import annotations

from typing import Any

from app.service.log.SystemAccessNotificationLogService import SystemAccessNotificationLogService
from nucleo.service import AdiantiJob


class SystemAccessNotificationJob(AdiantiJob):
    @classmethod
    def run(cls, param: Any = None) -> int:
        return SystemAccessNotificationLogService.send_notification_login()
