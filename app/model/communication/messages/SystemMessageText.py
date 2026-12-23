"""O texto de um envio, guardado uma vez para todos os que receberam. O código é o `sending_id` da mensagem.

Escrito por Erik Zilli em 2026: na origem cada destinatário ganha uma cópia.
"""

from __future__ import annotations

from typing import Any

from nucleo.database import TRecord


class SystemMessageText(TRecord):
    TABLENAME = "system_message_text"
    PRIMARYKEY = "id"

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        super().__init__(id, call_object_load)
        self.add_attribute("message")
