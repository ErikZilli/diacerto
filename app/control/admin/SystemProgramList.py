"""Lista de programas: as telas que podem ser liberadas para um grupo.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.lista import ListaDoTemplate, caminho_no_menu
from app.lib.util.ApplicationTranslator import _t
from nucleo.control import TPage, TWindow
from nucleo.core import AdiantiApplicationLoader
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.excecoes import NucleoError
from nucleo.util.std_class import StdClass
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
        self._acao(_t("Open"), [self, "on_open"], "far:folder-open green", ("controller",), se=_pode_abrir)
        self._montar("SystemProgramForm")

    @staticmethod
    def on_open(param: Any) -> None:
        classe = str(param.get("controller") or "")
        if not _tem_tela(StdClass(controller=classe)):
            raise NucleoError(_t("This program does not have a screen"))
        AdiantiCoreApplication.load_page(classe)


def _tem_tela(programa: Any) -> bool:
    classe = AdiantiApplicationLoader.autoload(str(programa.controller))
    return classe is not None and issubclass(classe, TPage | TWindow)


def _pode_abrir(programa: Any) -> bool:
    """Quem administra os programas pode não ter todos."""
    return _tem_tela(programa) and AdiantiCoreApplication.pode_executar(str(programa.controller))
