"""Documento da área de arquivos.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemUser import SystemUser
from app.model.apoio import eh_o_usuario_da_sessao, onde
from app.model.communication.alcance import compartilhado_com
from app.model.communication.documents.SystemDocumentBookmark import SystemDocumentBookmark
from app.model.communication.documents.SystemDocumentGroup import SystemDocumentGroup
from app.model.communication.documents.SystemDocumentUser import SystemDocumentUser
from nucleo.core.arquivos import esquecer_anexo, nome_do_anexo
from nucleo.core.excecoes import PermissaoNegadaError
from nucleo.database import TRecord

PASTA = Path("files/system/documents")


def _no_disco(id: Any, nome: Any) -> Path | None:
    """`filename` guarda o caminho inteiro, ou só o nome, como na origem. Nunca sai da pasta do documento."""
    if not nome:
        return None
    pasta = (PASTA / str(id)).resolve()
    arquivo = (pasta / str(nome) if Path(str(nome)).name == str(nome) else Path(str(nome))).resolve()
    return arquivo if arquivo.parent == pasta else None


class SystemDocument(TRecord):
    TABLENAME = "system_document"
    PRIMARYKEY = "id"
    IDPOLICY = "serial"

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        super().__init__(id, call_object_load)
        for coluna in (
            "system_user_id",
            "title",
            "description",
            "submission_date",
            "archive_date",
            "filename",
            "system_folder_id",
            "in_trash",
            "content",
            "content_type",
        ):
            self.add_attribute(coluna)

    def check_permission(self) -> None:
        """Só o dono."""
        if not eh_o_usuario_da_sessao(self.system_user_id):
            raise PermissaoNegadaError(_t("Permission denied"))

    def get_system_folder(self) -> Any:
        return onde("SystemFolder", id=self.system_folder_id).first() if self.system_folder_id else None

    def get_system_user(self) -> SystemUser | None:
        return SystemUser.find_in_transaction("permission", self.system_user_id)

    def is_bookmark(self, userid: Any) -> bool:
        return onde(SystemDocumentBookmark, system_user_id=userid, system_document_id=self.id).count() > 0

    def clear_parts(self) -> None:
        self._apagar_partes(self.id)

    @staticmethod
    def _apagar_partes(id: Any) -> None:
        onde(SystemDocumentUser, document_id=id).delete()
        onde(SystemDocumentGroup, document_id=id).delete()
        onde(SystemDocumentBookmark, system_document_id=id).delete()

    def delete(self, id: Any = None) -> int:
        """Apaga também o arquivo no disco, que não volta se a transação for desfeita."""
        documento = self if id is None or id == self.id else SystemDocument.find(id)
        if documento is None:
            return 0
        id, nome = documento.id, documento.filename
        self._apagar_partes(id)
        apagados = super().delete(id)
        arquivo = _no_disco(id, nome)
        if arquivo is not None:
            esquecer_anexo(arquivo)
            arquivo.unlink(missing_ok=True)
        return apagados

    def get_file(self) -> Path | None:
        """O arquivo enviado, ou None: o texto escrito na tela mora em `content`."""
        arquivo = _no_disco(self.id, self.filename)
        return arquivo if arquivo is not None and arquivo.is_file() else None

    def get_file_name(self) -> str | None:
        """O nome que o arquivo tinha ao ser enviado."""
        return nome_do_anexo(str(self.filename)) if self.filename else None

    def get_system_groups(self) -> dict[Any, Any]:
        """`{id: id}` dos grupos com quem foi compartilhado."""
        return onde(SystemDocumentGroup, document_id=self.id).get_indexed_array("system_group_id")

    def get_system_users(self) -> dict[Any, Any]:
        return onde(SystemDocumentUser, document_id=self.id).get_indexed_array("system_user_id")

    def has_permission(self, userid: Any, usergroupids: list[Any]) -> bool:
        """Dono, compartilhado com a pessoa ou com um grupo dela, ou dentro de uma pasta que ela pode ver."""
        if self.system_user_id == userid:
            return True
        ligacoes = [
            *onde(SystemDocumentUser, system_user_id=userid, document_id=self.id).load(),
            *onde(SystemDocumentGroup, system_group_id=usergroupids, document_id=self.id).load(),
        ]
        if ligacoes:
            return compartilhado_com(self.system_user_id, userid, ligacoes)
        pasta = self.get_system_folder()
        return pasta is not None and pasta.has_permission(userid, usergroupids)

    def has_user_access(self, userid: Any) -> bool:
        return onde(SystemDocumentUser, system_user_id=userid, document_id=self.id).count() > 0

    def has_group_access(self, usergroupids: list[Any]) -> bool:
        return onde(SystemDocumentGroup, system_group_id=usergroupids, document_id=self.id).count() > 0
