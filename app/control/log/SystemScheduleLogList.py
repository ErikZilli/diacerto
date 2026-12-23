"""Resultado das tarefas agendadas.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.lista import sim_ou_nao
from app.lib.control.log.lista_de_log import ListaDeLog, momento
from app.lib.util.ApplicationTranslator import _t
from nucleo.widget.form import TEntry


class SystemScheduleLogList(ListaDeLog):
    _busca_rapida = "title"

    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar_log("SystemScheduleLog", _t("Schedules"))
        self._filtro(_t("Title"), TEntry("title"))
        self._filtro(_t("Class"), TEntry("class_name"))
        self._periodo()
        self._coluna("id", "Id", "center", 70)
        self._coluna("logdate", _t("Time"), "center", transformador=momento)
        self._coluna("title", _t("Title"))
        self._coluna("{class_name}::{method}()", _t("Method"), "center", ordena=False, some_em=820)
        self._coluna("status", _t("Success"), "center", transformador=sim_ou_nao)
        self._coluna("message", _t("Message"), ordena=False)
        self._montar()
