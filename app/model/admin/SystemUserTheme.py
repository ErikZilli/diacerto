"""Modo claro ou escuro que a pessoa escolheu, para a tela (`main_mode`) e para o menu (`menu_mode`)."""

from __future__ import annotations

from typing import Any

from nucleo.database import TRecord


class SystemUserTheme(TRecord):
    TABLENAME = "system_user_theme"
    PRIMARYKEY = "id"
    IDPOLICY = "serial"

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        super().__init__(id, call_object_load)
        for coluna in ("system_user_id", "main_mode", "menu_mode"):
            self.add_attribute(coluna)
