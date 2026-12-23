"""Recarrega as permissões de quem está na sessão. Serve a quem chama por ação ou endereço próprio.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.service.system.SystemPermissionService import SystemPermissionService
from nucleo.control import TPage
from nucleo.widget.base import TScript


class SystemPermissionController(TPage):
    @staticmethod
    def reload_permissions(param: Any = None) -> None:
        SystemPermissionService.reload_permissions()
        TScript.create("reload_shell")
