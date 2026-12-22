"""Usuários da unidade em que a pessoa está, para o gestor dela.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.control.admin.usuarios import ListaDeUsuarios
from app.model.admin.SystemUser import SystemUser
from app.service.auth.SystemUnitManagerService import SystemUnitManagerService
from nucleo.database import TCriteria, TFilter


class SystemUnitUsersList(ListaDeUsuarios):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        criterio = TCriteria()
        criterio.add(TFilter("id", "IN", SystemUnitManagerService.get_reachable_user_ids()))
        self.set_criteria(criterio)
        self._montar_usuarios("SystemUnitUserForm")

    def _exigir_alcance(self, usuario: SystemUser) -> None:
        SystemUnitManagerService.check(usuario)
