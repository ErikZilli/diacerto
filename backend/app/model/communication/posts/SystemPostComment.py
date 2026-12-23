"""Comentário em uma notícia.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.model.admin.SystemUser import SystemUser
from app.model.apoio import data_e_hora, onde
from app.service.system.SystemPhotoService import SystemPhotoService
from nucleo.database import TRecord
from nucleo.widget.base import TElement


class SystemPostComment(TRecord):
    TABLENAME = "system_post_comment"
    PRIMARYKEY = "id"
    IDPOLICY = "serial"
    CREATEDAT = "created_at"

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        super().__init__(id, call_object_load)
        for coluna in ("comment", "system_post_id", "system_user_id", "created_at"):
            self.add_attribute(coluna)

    def get_system_user(self) -> SystemUser | None:
        return SystemUser.find_in_transaction("permission", self.system_user_id)

    def get_system_post(self) -> Any:
        return onde("SystemPost", id=self.system_post_id).first()

    def get_date(self) -> str:
        return data_e_hora(self.created_at)

    def get_html_content(self) -> TElement:
        """O comentário entra como texto: marcação escrita pela pessoa aparece, não é interpretada."""
        autor = self.get_system_user()
        data = TElement.tag("div", self.get_date(), {"class": "post-comment-date"})
        nome = TElement.tag("b", autor.name if autor else "")
        texto = TElement.tag("div", [data, nome, str(self.comment)])
        foto = SystemPhotoService.get_image(autor.id if autor else None)
        return TElement.tag("div", [foto, texto], {"class": "post-comment com-foto"})
