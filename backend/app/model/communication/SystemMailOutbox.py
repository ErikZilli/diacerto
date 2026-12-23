"""Caixa de saída: todo e-mail do sistema para aqui, nenhum é enviado."""

from __future__ import annotations

from typing import Any

from nucleo.database import TRecord


class SystemMailOutbox(TRecord):
    """`recipients`, `cc`, `bcc`, `reply_to` e `attachments` são listas em JSON. Gravado pelo TMail.

    `system_user_id` só vem no chamado de suporte: é quem abriu.
    """

    TABLENAME = "system_mail_outbox"
    PRIMARYKEY = "id"
    IDPOLICY = "serial"
    CREATEDAT = "created_at"

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        super().__init__(id, call_object_load)
        for coluna in (
            "created_at",
            "sender",
            "recipients",
            "cc",
            "bcc",
            "reply_to",
            "subject",
            "body",
            "body_type",
            "attachments",
            "system_user_id",
        ):
            self.add_attribute(coluna)
