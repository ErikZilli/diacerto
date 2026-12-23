"""Lista de usuários do sistema.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.admin.usuarios import ListaDeUsuarios


class SystemUserList(ListaDeUsuarios):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._montar_usuarios("SystemUserForm")
