"""Notificação para um usuário.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.util.ApplicationTranslator import _t
from app.model.apoio import transacao, usuario_da_sessao
from nucleo.control import TAction
from nucleo.core.relogio import agora_texto
from nucleo.database import TRecord


class SystemNotification(TRecord):
    TABLENAME = "system_notification"
    PRIMARYKEY = "id"
    IDPOLICY = "serial"

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        super().__init__(id, call_object_load)
        for coluna in (
            "system_user_id",
            "system_user_to_id",
            "subject",
            "message",
            "dt_message",
            "action_url",
            "action_label",
            "icon",
            "checked",
        ):
            self.add_attribute(coluna)

    def get_icon_ok(self) -> str:
        """`far fa-bell` vira `far:bell`, o formato do TIcon."""
        icone = str(self.icon or "")
        for antigo, novo in (("fa fa-", "fa:"), ("far fa-", "far:"), ("fas fa-", "fas:")):
            icone = icone.replace(antigo, novo)
        return icone

    def get_action_name(self) -> str:
        return self.action_label or _t("Open" if self.action_url else "Mark as read")

    def get_action_icon(self) -> str:
        return self.get_icon_ok() or ("fas:arrow-right" if self.action_url else "fas:check")

    def get_check_style(self) -> str:
        riscado = "text-decoration:line-through;color: var(--bs-secondary);"
        return riscado if self.checked == "Y" else ""

    @classmethod
    def register(
        cls,
        user_to: Any,
        subject: str,
        message: str,
        action: TAction | str | None,
        label: str | None,
        icon: str | None = None,
        date: str | None = None,
    ) -> None:
        with transacao("communication"):
            cls.create(
                {
                    "system_user_id": usuario_da_sessao(),
                    "system_user_to_id": user_to,
                    "subject": subject,
                    "message": message,
                    "dt_message": date or agora_texto(),
                    "action_url": action.serialize(False) if isinstance(action, TAction) else action,
                    "action_label": label,
                    "icon": icon,
                    "checked": "N",
                }
            )
