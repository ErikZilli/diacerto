"""Pasta da área de arquivos, que pode ficar dentro de outra.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemUser import SystemUser
from app.model.apoio import eh_o_usuario_da_sessao, onde
from app.model.communication.alcance import compartilhado_com
from app.model.communication.documents.SystemDocument import SystemDocument
from app.model.communication.documents.SystemFolderBookmark import SystemFolderBookmark
from app.model.communication.documents.SystemFolderGroup import SystemFolderGroup
from app.model.communication.documents.SystemFolderUser import SystemFolderUser
from nucleo.core.excecoes import PermissaoNegadaError
from nucleo.database import TRecord


class SystemFolder(TRecord):
    TABLENAME = "system_folder"
    PRIMARYKEY = "id"
    IDPOLICY = "serial"
    CREATEDAT = "created_at"

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        super().__init__(id, call_object_load)
        for coluna in ("system_user_id", "name", "created_at", "system_folder_parent_id", "in_trash"):
            self.add_attribute(coluna)

    def check_permission(self) -> None:
        """Só o dono."""
        if not eh_o_usuario_da_sessao(self.system_user_id):
            raise PermissaoNegadaError(_t("Permission denied"))

    def is_bookmark(self, userid: Any) -> bool:
        return onde(SystemFolderBookmark, system_user_id=userid, system_folder_id=self.id).count() > 0

    def get_system_user(self) -> SystemUser | None:
        return SystemUser.find_in_transaction("permission", self.system_user_id)

    def get_system_folder_parent(self) -> SystemFolder | None:
        return SystemFolder.find(self.system_folder_parent_id) if self.system_folder_parent_id else None

    def daqui_para_cima(self) -> Iterator[SystemFolder]:
        """Esta pasta, a de fora, a de fora dela... Para se achar uma repetida (pasta dentro de si mesma)."""
        vistas: set[Any] = set()
        pasta: SystemFolder | None = self
        while pasta is not None and pasta.id not in vistas:
            vistas.add(pasta.id)
            yield pasta
            pasta = pasta.get_system_folder_parent()

    # --- lista de pastas -----------------------------------------------------------------------------

    @classmethod
    def get_folders(cls, userid: Any = None, group_ids: list[Any] | None = None) -> dict[Any, str]:
        """`{id: "Pasta/Subpasta"}`, fora as da lixeira. Com `userid`, só as que a pessoa pode ver."""
        filhas: dict[Any, list[SystemFolder]] = {}
        for pasta in cls.order_by("name").load():
            if pasta.in_trash != "Y":
                filhas.setdefault(pasta.system_folder_parent_id, []).append(pasta)
        caminhos: dict[Any, str] = {}

        def descer(mae: Any, prefixo: str, mae_visivel: bool) -> None:
            for pasta in filhas.get(mae, ()):
                visivel = mae_visivel or pasta.system_user_id == userid
                visivel = visivel or pasta._compartilhada_aqui(userid, group_ids or [])
                if visivel:
                    caminhos[pasta.id] = prefixo + str(pasta.name)
                descer(pasta.id, f"{prefixo}{pasta.name}/", visivel)

        descer(None, "", userid is None)
        return caminhos

    def get_files(self) -> list[SystemDocument]:
        return onde(SystemDocument, system_folder_id=self.id).load()

    def get_child_folders(self) -> list[SystemFolder]:
        return onde(SystemFolder, system_folder_parent_id=self.id).load()

    # --- exclusão ------------------------------------------------------------------------------------

    def clear_parts(self) -> None:
        self._apagar_partes(self.id)

    @staticmethod
    def _apagar_partes(id: Any) -> None:
        for ligacao in (SystemFolderUser, SystemFolderGroup, SystemFolderBookmark):
            onde(ligacao, system_folder_id=id).delete()

    def delete(self, id: Any = None) -> int:
        """Apaga com tudo o que tem dentro."""
        id = id or self.id
        self._apagar_partes(id)
        for documento in onde(SystemDocument, system_folder_id=id).load():
            documento.delete()
        for pasta in onde(SystemFolder, system_folder_parent_id=id).load():
            pasta.delete()
        return super().delete(id)

    # --- acesso --------------------------------------------------------------------------------------

    def get_system_groups(self) -> dict[Any, Any]:
        """`{id: id}` dos grupos com quem foi compartilhada."""
        return onde(SystemFolderGroup, system_folder_id=self.id).get_indexed_array("system_group_id")

    def get_system_users(self) -> dict[Any, Any]:
        return onde(SystemFolderUser, system_folder_id=self.id).get_indexed_array("system_user_id")

    def _compartilhada_aqui(self, userid: Any, usergroupids: list[Any]) -> bool:
        ligacoes = [
            *onde(SystemFolderUser, system_user_id=userid, system_folder_id=self.id).load(),
            *onde(SystemFolderGroup, system_group_id=usergroupids, system_folder_id=self.id).load(),
        ]
        return compartilhado_com(self.system_user_id, userid, ligacoes)

    def has_permission(self, userid: Any, usergroupids: list[Any]) -> bool:
        """Dono ou compartilhada, aqui ou em uma pasta de fora."""
        return any(
            pasta.system_user_id == userid or pasta._compartilhada_aqui(userid, usergroupids)
            for pasta in self.daqui_para_cima()
        )

    def is_shared(self, userid: Any, usergroupids: list[Any]) -> bool:
        """Compartilhada, aqui ou em uma pasta de fora. Uma pasta na lixeira interrompe a procura."""
        for pasta in self.daqui_para_cima():
            if pasta.in_trash == "Y":
                return False
            if pasta._compartilhada_aqui(userid, usergroupids):
                return True
        return False

    def is_trashed(self) -> bool:
        """Está na lixeira, ou dentro de uma pasta que está."""
        return any(pasta.in_trash == "Y" for pasta in self.daqui_para_cima())

    def has_user_access(self, userid: Any) -> bool:
        return onde(SystemFolderUser, system_user_id=userid, system_folder_id=self.id).count() > 0

    def has_group_access(self, usergroupids: list[Any]) -> bool:
        return onde(SystemFolderGroup, system_group_id=usergroupids, system_folder_id=self.id).count() > 0
