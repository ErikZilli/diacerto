"""Lista de grupos.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.lista import ListaDoTemplate
from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemGroup import SystemGroup
from nucleo.core.excecoes import NucleoError
from nucleo.database import TTransaction
from nucleo.widget.form import TEntry


class SystemGroupList(ListaDoTemplate):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar("permission", "SystemGroup", _t("Groups"))
        self._filtro("Id", TEntry("id"), "=")
        self._filtro(_t("Name"), TEntry("name"))
        self._coluna("id", "Id", "center", 70)
        self._coluna("name", _t("Name"))
        self._editar_e_excluir("SystemGroupForm")
        self._acao(_t("Clone"), [self, "on_clone"], "far:clone green", grava=True)
        self._montar("SystemGroupForm")

    def on_clone(self, param: Any) -> None:
        if not (param or {}).get("id"):
            raise NucleoError(_t("Invalid parameter (^1) in ^2", "id", "param"))
        with TTransaction.open("permission"):
            SystemGroup(param["id"]).clone_group()
        self.on_reload({})
