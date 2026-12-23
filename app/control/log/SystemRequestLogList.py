"""Requisições atendidas. Só grava com `general.request_log` ligado.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.log.lista_de_log import ListaDeLog, momento, quem_fez
from app.lib.util.ApplicationTranslator import _t
from nucleo.widget.form import TCombo, TEntry


class SystemRequestLogList(ListaDeLog):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar_log("SystemRequestLog", _t("Request Log"))
        origem = TCombo("endpoint")
        origem.add_items({"cli": "CLI", "rest": "REST", "web": "WEB"})
        self._filtro(_t("Login name"), TEntry("login"))
        self._filtro(_t("Program"), TEntry("class_name"))
        self._sessao()
        self._filtro("Endpoint", origem, "=")
        self._periodo()
        self._coluna("id", "Id", "center", 70)
        self._coluna("logdate", _t("Time"), "center", transformador=momento)
        self._coluna("login", _t("Login name"), "center", transformador=quem_fez)
        self._coluna("access_ip", "IP", "center", ordena=False, some_em=1100)
        self._coluna("{class_name}{class_method_formatted}", _t("Program"), ordena=False)
        self._coluna(
            "endpoint", "Endpoint", "center", some_em=820, transformador=lambda v: str(v or "").upper()
        )
        self._coluna("request_method", _t("Method"), "center", ordena=False, some_em=820)
        self._coluna("response_status", _t("Status"), "center", some_em=820)
        self._coluna("request_duration", f"{_t('Duration')} (ms)", "center")
        self._acao(_t("Request Log"), ["SystemRequestLogView", "on_load"], "fas:search blue")
        self._acao(
            "SQL",
            ["SystemSqlLogList", "filter_request"],
            "fas:database orange",
            parametros={"request_id": "{id}"},
        )
        self._montar()
