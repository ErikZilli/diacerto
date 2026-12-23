"""Telas que mostram o servidor por dentro: a permissão do programa não basta, é preciso ser administrador."""

from __future__ import annotations

from typing import Any

from app.lib.util.ApplicationTranslator import _t
from app.model.administradores import ids_de
from nucleo.control import TPage
from nucleo.core.excecoes import NucleoError
from nucleo.registry import TSession


class TelaDeAdministrador(TPage):
    def __init__(self, param: Any = None) -> None:
        """Quem é de `permission.admin_groups`. Vale para todo método, porque toda chamada passa por aqui."""
        if not set(TSession.get_value("usergroupids") or ()) & ids_de("admin_groups"):
            raise NucleoError(_t("Permission denied"))
        super().__init__(param)
