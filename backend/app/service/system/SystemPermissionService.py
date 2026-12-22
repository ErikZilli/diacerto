"""Recarrega na sessão o que a pessoa pode fazer.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from app.model.admin.SystemUser import SystemUser
from app.model.apoio import transacao
from app.service.auth.ApplicationAuthenticationService import ApplicationAuthenticationService
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.registry import TSession


class SystemPermissionService:
    @staticmethod
    def reload_permissions(goto: bool = True) -> None:
        """Depois de mudar grupos ou programas. Mantém a unidade escolhida, se ela ainda for da pessoa."""
        if not ApplicationAuthenticationService.check_session():
            return
        unidade = TSession.get_value("userunitid")
        with transacao("permission"):
            usuario = SystemUser(TSession.get_value("userid"))
            ApplicationAuthenticationService.load_session_vars(usuario)
            if unidade in usuario.get_system_user_unit_ids():
                ApplicationAuthenticationService.set_unit(unidade)
            inicial = usuario.frontpage
        if goto:
            AdiantiCoreApplication.goto_page(inicial.controller if inicial else "EmptyPage")
