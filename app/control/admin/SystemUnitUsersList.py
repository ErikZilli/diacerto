"""Usuários da unidade em que a pessoa está, para o gestor dela.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.lib.control.admin.usuarios import ListaDeUsuarios
from app.model.admin.SystemGroup import SystemGroup
from app.model.admin.SystemRole import SystemRole
from app.model.admin.SystemUnit import SystemUnit
from app.model.admin.SystemUser import SystemUser
from app.service.auth.SystemUnitManagerService import SystemUnitManagerService
from nucleo.database import TCriteria, TFilter
from nucleo.registry import TSession
from nucleo.widget.template import THtmlRenderer

_CARTAO = Path(__file__).resolve().parents[2] / "resources/system/admin/unit_users.html"


class SystemUnitUsersList(ListaDeUsuarios):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        criterio = TCriteria()
        criterio.add(TFilter("id", "IN", SystemUnitManagerService.get_reachable_user_ids()))
        self.set_criteria(criterio)
        self._montar_usuarios("SystemUnitUserForm")
        cartao = THtmlRenderer(_CARTAO)
        cartao.enable_translation()
        cartao.enable_section("main", {"unit_name": TSession.get_value("userunitname")})
        self.insert(0, cartao)

    def _exigir_alcance(self, usuario: SystemUser) -> None:
        SystemUnitManagerService.check(usuario)

    def _copiar(self, usuario: SystemUser) -> None:
        """A cópia fica só nesta unidade, com os grupos e papéis que o gestor pode dar."""
        grupos = SystemUnitManagerService.get_grantable_group_ids() & set(usuario.get_system_user_group_ids())
        papeis = SystemUnitManagerService.get_grantable_role_ids() & set(usuario.get_system_user_role_ids())
        usuario.system_unit_id = SystemUnitManagerService.get_unit()
        usuario.clone_user(with_access=False)
        usuario.add_system_user_unit(SystemUnit(usuario.system_unit_id))
        for id in grupos:
            usuario.add_system_user_group(SystemGroup(id))
        for id in papeis:
            usuario.add_system_user_role(SystemRole(id))
