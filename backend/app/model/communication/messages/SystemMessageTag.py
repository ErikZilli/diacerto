"""Marcador de uma mensagem.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.model.apoio import onde, usuario_da_sessao
from nucleo.database import TRecord


class SystemMessageTag(TRecord):
    TABLENAME = "system_message_tag"
    PRIMARYKEY = "id"
    IDPOLICY = "serial"

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        super().__init__(id, call_object_load)
        for coluna in ("system_message_id", "tag"):
            self.add_attribute(coluna)

    @classmethod
    def get_tag_list(cls) -> list[dict[str, str]]:
        """Marcadores das mensagens recebidas pela pessoa da sessão: `[{"tag": "urgente"}]`."""
        consulta = onde(cls, **{"system_message.system_user_to_id": usuario_da_sessao()})
        consulta.join("system_message", {"system_message.id": "system_message_tag.system_message_id"})
        consulta.select("system_message_tag.id", "tag")
        return [{"tag": tag} for tag in consulta.get_indexed_array("tag")]
