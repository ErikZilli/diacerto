"""Quem entrou no sistema, e quem entrou como outra pessoa.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.log.lista_de_log import ListaDeLog, momento
from app.lib.util.ApplicationTranslator import _t
from nucleo.widget.base import TElement
from nucleo.widget.form import TEntry


class SystemAccessLogList(ListaDeLog):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar_log("SystemAccessLog", _t("Access Log"))
        self._filtro(_t("Login name"), TEntry("login"))
        self._periodo("login_time")
        self._coluna("id", "Id", "center", 70)
        self._coluna("login", _t("Login name"), transformador=_login)
        self._coluna("impersonated_by", _t("Impersonated by"), some_em=820, transformador=_por_quem)
        self._coluna("login_time", _t("Login time"), "center", transformador=momento)
        self._coluna("logout_time", _t("Logout time"), "center", some_em=820, transformador=momento)
        self._coluna("access_ip", "IP", "center", some_em=820)
        for rotulo, classe, icone in (
            (_t("SQL Log"), "SystemSqlLogList", "fas:database blue"),
            (_t("Change Log"), "SystemChangeLogView", "fas:film green"),
            (_t("Request Log"), "SystemRequestLogList", "fas:globe orange"),
        ):
            self._acao(rotulo, [classe, "filter_session"], icone, parametros={"session_id": "{sessionid}"})
        self._montar()


def _login(valor: Any, registro: Any) -> Any:
    if registro.impersonated != "Y":
        return valor
    texto = TElement("span")
    texto.add(f"{valor} ", TElement.tag("span", _t("Impersonated"), {"class": "label label-info"}))
    return texto


def _por_quem(valor: Any) -> Any:
    return TElement.tag("span", "SSO", {"class": "label label-warning"}) if valor == "***SSO***" else valor
