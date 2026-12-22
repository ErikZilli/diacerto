"""Lista de programas: as telas que podem ser liberadas para um grupo.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.control.lista import ListaDoTemplate, caminho_no_menu
from app.lib.util.ApplicationTranslator import _t
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.widget.form import TEntry


class SystemProgramList(ListaDoTemplate):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar("permission", "SystemProgram", _t("Programs"))
        self._filtro(_t("Name"), TEntry("name"))
        self._filtro(_t("Controller"), TEntry("controller"))
        self._coluna("id", "Id", "center", 70)
        self._coluna("controller", _t("Controller"))
        self._coluna("name", _t("Name"), some_em=820)
        self._coluna(
            "{controller}", _t("Menu path"), ordena=False, some_em=1100, transformador=caminho_no_menu
        )
        self._editar_e_excluir("SystemProgramForm")
        self._acao(_t("Open"), [self, "on_open"], "far:folder-open green", ("controller",))
        self._montar("SystemProgramForm")

    @staticmethod
    def on_open(param: Any) -> None:
        AdiantiCoreApplication.load_page(str(param.get("controller") or ""))
