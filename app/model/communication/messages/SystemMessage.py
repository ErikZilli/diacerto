"""Mensagem de um usuário para outro.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemUser import SystemUser
from app.model.apoio import data_e_hora, eh_o_usuario_da_sessao, onde, transacao
from app.model.communication.messages.SystemMessageTag import SystemMessageTag
from app.model.communication.messages.SystemMessageText import SystemMessageText
from nucleo.core.excecoes import PermissaoNegadaError
from nucleo.database import TRecord


class SystemMessage(TRecord):
    TABLENAME = "system_message"
    PRIMARYKEY = "id"
    IDPOLICY = "serial"

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        self._texto: Any = None
        super().__init__(id, call_object_load)
        for coluna in (
            "system_user_id",
            "system_user_to_id",
            "subject",
            "dt_message",
            "checked",
            "removed",
            "viewed",
            "attachments",
            "sending_id",
        ):
            self.add_attribute(coluna)

    # --- o texto, que é um só para todas as mensagens do mesmo envio ---

    def from_array(self, data: Any, check_attribute_list: bool = True) -> None:
        dados = dict(data) if isinstance(data, Mapping) else dict(iter(data))
        if "message" in dados:
            self._texto = dados.pop("message")
        super().from_array(dados, check_attribute_list)

    def get_message(self) -> Any:
        """Lido do banco na primeira vez."""
        if self._texto is None and self.sending_id:
            with transacao("communication"):
                guardado = onde(SystemMessageText, id=self.sending_id).first()
            self._texto = guardado.message if guardado else None
        return self._texto

    def set_message(self, texto: Any) -> None:
        self._texto = texto

    def store(self) -> None:
        """A primeira mensagem de um envio dá o código dele. As outras já chegam com ele, e sem texto."""
        super().store()
        if not self["sending_id"]:
            self["sending_id"] = self.id
            onde(SystemMessage, id=self.id).update({"sending_id": self.id})
        if self._texto is not None:
            guardado = onde(SystemMessageText, id=self.sending_id).first()
            if guardado is None or guardado.message != self._texto:
                texto = SystemMessageText()
                texto.from_array({"id": self.sending_id, "message": self._texto})
                texto.store()

    def check_permission(self) -> None:
        """Só o destinatário."""
        if not eh_o_usuario_da_sessao(self.system_user_to_id):
            raise PermissaoNegadaError(_t("Permission denied"))

    def get_user_from(self) -> SystemUser | None:
        return SystemUser.find_in_transaction("permission", self.system_user_id)

    def get_user_to(self) -> SystemUser | None:
        return SystemUser.find_in_transaction("permission", self.system_user_to_id)

    def get_user_mixed(self) -> SystemUser | None:
        """A outra pessoa da conversa."""
        fui_eu = eh_o_usuario_da_sessao(self.system_user_id)
        return self.get_user_to() if fui_eu else self.get_user_from()

    def get_recipient_ids(self) -> list[int]:
        """Todos os que receberam esta mensagem no mesmo envio."""
        copias = onde(SystemMessage, sending_id=self.sending_id).load() if self.sending_id else [self]
        return sorted({copia.system_user_to_id for copia in copias} - {None})

    def get_date(self) -> str:
        return data_e_hora(self.dt_message)

    def delete(self, id: Any = None) -> int:
        id = id or self.id
        envio = [linha.sending_id for linha in onde(SystemMessage, id=id).load()]
        onde(SystemMessageTag, system_message_id=id).delete()
        apagadas = super().delete(id)
        if envio and not onde(SystemMessage, sending_id=envio[0]).count():
            onde(SystemMessageText, id=envio[0]).delete()
        return apagadas
