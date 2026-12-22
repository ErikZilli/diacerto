"""Programa: uma página do sistema que se libera por grupo ou por usuário.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.model.admin.SystemGroupProgram import SystemGroupProgram
from app.model.admin.SystemProgramMethodRole import SystemProgramMethodRole
from app.model.admin.SystemRole import SystemRole
from app.model.admin.SystemUserProgram import SystemUserProgram
from app.model.administradores import manter_administrador
from app.model.apoio import onde
from app.model.ligacoes import apagar
from app.model.log.SystemChangeLogTrait import SystemChangeLogTrait
from nucleo.database import TRecord


class SystemProgram(SystemChangeLogTrait, TRecord):
    TABLENAME = "system_program"
    PRIMARYKEY = "id"
    IDPOLICY = "max"

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        super().__init__(id, call_object_load)
        for coluna in ("name", "controller"):
            self.add_attribute(coluna)

    @classmethod
    def find_by_controller(cls, controller: str) -> SystemProgram | None:
        return onde(cls, controller=controller).first()

    def add_system_group(self, systemgroup: Any) -> None:
        SystemGroupProgram.create({"system_program_id": self.id, "system_group_id": systemgroup.id})

    def add_system_method_role(self, method_name: str, systemrole: SystemRole) -> None:
        """A partir daqui só quem tem um dos papéis do método pode executá-lo."""
        SystemProgramMethodRole.create(
            {"system_program_id": self.id, "system_role_id": systemrole.id, "method_name": method_name}
        )

    def get_system_groups(self) -> list[Any]:
        ligacoes = onde(SystemGroupProgram, system_program_id=self.id).load()
        return onde("SystemGroup", id=[x.system_group_id for x in ligacoes]).order_by("id").load()

    def get_system_method_roles(self) -> list[SystemProgramMethodRole]:
        return onde(SystemProgramMethodRole, system_program_id=self.id).load()

    def clear_parts(self) -> None:
        """Não mexe nos usuários que têm o programa direto: isso é da tela de usuário."""
        apagar(SystemGroupProgram, system_program_id=self.id)
        apagar(SystemProgramMethodRole, system_program_id=self.id)

    def delete(self, id: Any = None) -> int:
        id = id or self.id
        with manter_administrador():
            for ligacao in (SystemGroupProgram, SystemUserProgram, SystemProgramMethodRole):
                apagar(ligacao, system_program_id=id)
            return super().delete(id)
