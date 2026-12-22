"""Página de conteúdo interno.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.model.admin.SystemUser import SystemUser
from app.model.apoio import data_e_hora, onde
from app.model.communication.pages.SystemWikiShareGroup import SystemWikiShareGroup
from app.model.communication.pages.SystemWikiTag import SystemWikiTag
from nucleo.database import TRecord


class SystemWikiPage(TRecord):
    TABLENAME = "system_wiki_page"
    PRIMARYKEY = "id"
    IDPOLICY = "serial"
    CREATEDBY = "system_user_id"
    CREATEDAT = "created_at"
    UPDATEDBY = "updated_by"
    UPDATEDAT = "updated_at"

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        super().__init__(id, call_object_load)
        for coluna in (
            "system_user_id",
            "created_at",
            "updated_at",
            "title",
            "description",
            "content",
            "active",
            "searchable",
            "updated_by",
        ):
            self.add_attribute(coluna)

    def on_before_store(self, dados: Any) -> None:
        dados.description = dados.title

    def clear_parts(self) -> None:
        self._apagar_partes(self.id)

    @staticmethod
    def _apagar_partes(id: Any) -> None:
        onde(SystemWikiTag, system_wiki_page_id=id).delete()
        onde(SystemWikiShareGroup, system_wiki_page_id=id).delete()

    def delete(self, id: Any = None) -> int:
        id = id or self.id
        self._apagar_partes(id)
        return super().delete(id)

    def get_author(self) -> SystemUser | None:
        return SystemUser.find_in_transaction("permission", self.system_user_id)

    def get_updater(self) -> SystemUser | None:
        return SystemUser.find_in_transaction("permission", self.updated_by)

    def get_date_created(self) -> str:
        return data_e_hora(self.created_at)

    def get_date_updated(self) -> str:
        """Da última alteração, ou da criação se nunca foi alterada."""
        return data_e_hora(self.updated_at or self.created_at)

    def get_tags(self) -> dict[str, str]:
        return onde(SystemWikiTag, system_wiki_page_id=self.id).get_indexed_array("tag")
