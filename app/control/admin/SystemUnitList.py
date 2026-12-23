"""Lista de unidades.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.lista import ListaDoTemplate
from app.lib.util.ApplicationTranslator import _t
from nucleo.widget.form import TEntry


class SystemUnitList(ListaDoTemplate):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar("permission", "SystemUnit", _t("Units"))
        self._filtro("Id", TEntry("id"), "=")
        self._filtro(_t("Name"), TEntry("name"))
        self._coluna("id", "Id", "center", 70)
        self._coluna("name", _t("Name"))
        self._coluna("custom_code", _t("Custom code"), ordena=False)
        self._editar_e_excluir("SystemUnitForm")
        self._montar("SystemUnitForm")
