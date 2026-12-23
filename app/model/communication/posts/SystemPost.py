"""Notícia do mural.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.model.admin.SystemUser import SystemUser
from app.model.apoio import data_e_hora, onde, usuario_da_sessao
from app.model.communication.posts.SystemPostComment import SystemPostComment
from app.model.communication.posts.SystemPostLike import SystemPostLike
from app.model.communication.posts.SystemPostShareGroup import SystemPostShareGroup
from app.model.communication.posts.SystemPostTag import SystemPostTag
from nucleo.database import TRecord
from nucleo.widget.base import TElement


class SystemPost(TRecord):
    TABLENAME = "system_post"
    PRIMARYKEY = "id"
    IDPOLICY = "serial"
    CREATEDAT = "created_at"
    UPDATEDAT = "updated_at"
    CREATEDBY = "system_user_id"
    UPDATEDBY = "updated_by"

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        super().__init__(id, call_object_load)
        for coluna in (
            "system_user_id",
            "title",
            "content",
            "created_at",
            "updated_at",
            "updated_by",
            "active",
        ):
            self.add_attribute(coluna)

    def clear_parts(self) -> None:
        self._apagar_partes(self.id)

    @staticmethod
    def _apagar_partes(id: Any) -> None:
        for parte in (SystemPostTag, SystemPostShareGroup, SystemPostComment, SystemPostLike):
            onde(parte, system_post_id=id).delete()

    def delete(self, id: Any = None) -> int:
        id = id or self.id
        self._apagar_partes(id)
        return super().delete(id)

    def get_author(self) -> SystemUser | None:
        return SystemUser.find_in_transaction("permission", self.system_user_id)

    def get_updater(self) -> SystemUser | None:
        return SystemUser.find_in_transaction("permission", self.updated_by)

    def get_count_likes(self) -> int:
        return onde(SystemPostLike, system_post_id=self.id).count()

    def get_count_comments(self) -> int:
        return onde(SystemPostComment, system_post_id=self.id).count()

    def get_date(self) -> str:
        return data_e_hora(self.created_at)

    def get_liked(self, userid: Any = None) -> bool:
        """Se a pessoa (padrão: a da sessão) curtiu."""
        userid = usuario_da_sessao() if userid is None else userid
        return onde(SystemPostLike, system_post_id=self.id, system_user_id=userid).count() > 0

    def get_tags(self) -> dict[str, str]:
        return onde(SystemPostTag, system_post_id=self.id).get_indexed_array("tag")

    def get_tags_formatted(self) -> list[TElement]:
        return [TElement.tag("span", tag, {"class": "badge bg-green"}) for tag in self.get_tags()]
