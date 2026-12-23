"""Grupo de usuários, com os programas que ele libera.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.model.admin.SystemGroupProgram import SystemGroupProgram
from app.model.admin.SystemProgram import SystemProgram
from app.model.admin.SystemUserGroup import SystemUserGroup
from app.model.administradores import manter_administrador
from app.model.apoio import onde
from app.model.ligacoes import apagar
from app.model.log.SystemChangeLogTrait import SystemChangeLogTrait
from nucleo.database import TRecord


class SystemGroup(SystemChangeLogTrait, TRecord):
    TABLENAME = "system_group"
    PRIMARYKEY = "id"
    IDPOLICY = "serial"

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        super().__init__(id, call_object_load)
        for coluna in ("name",):
            self.add_attribute(coluna)

    def clone_group(self) -> None:
        """Grava uma cópia, com os mesmos programas e usuários. Este objeto passa a ser a cópia."""
        programas, usuarios = self.get_system_programs(), self.get_system_users()
        del self.id
        self["name"] = f"{self['name']} (clone)"
        self.store()
        for programa in programas:
            self.add_system_program(programa)
        for usuario in usuarios:
            self.add_system_user(usuario)

    def add_system_program(self, systemprogram: SystemProgram) -> None:
        if not onde(SystemGroupProgram, system_program_id=systemprogram.id, system_group_id=self.id).count():
            SystemGroupProgram.create({"system_program_id": systemprogram.id, "system_group_id": self.id})

    def add_system_user(self, systemuser: Any) -> None:
        if not onde(SystemUserGroup, system_user_id=systemuser.id, system_group_id=self.id).count():
            SystemUserGroup.create({"system_user_id": systemuser.id, "system_group_id": self.id})

    def get_system_programs(self) -> list[SystemProgram]:
        ligacoes = onde(SystemGroupProgram, system_group_id=self.id).load()
        return onde(SystemProgram, id=[x.system_program_id for x in ligacoes]).order_by("id").load()

    def get_system_users(self) -> list[Any]:
        ligacoes = onde(SystemUserGroup, system_group_id=self.id).load()
        return onde("SystemUser", id=[x.system_user_id for x in ligacoes]).order_by("id").load()

    def clear_parts(self) -> None:
        self._apagar_partes(self.id)

    @staticmethod
    def _apagar_partes(id: Any) -> None:
        apagar(SystemGroupProgram, system_group_id=id)
        apagar(SystemUserGroup, system_group_id=id)

    def delete(self, id: Any = None) -> int:
        from app.model.communication.saida import tirar_grupo  # ele também precisa deste modelo

        id = id or self.id
        with manter_administrador():
            self._apagar_partes(id)
            apagados = super().delete(id)
        tirar_grupo(id)
        return apagados
