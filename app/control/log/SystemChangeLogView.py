"""O que mudou em cada registro: valor antigo, valor novo e quem mudou.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.log.lista_de_log import ListaDeLog, momento, quem_fez
from app.lib.util.ApplicationTranslator import _t
from nucleo.widget.base import TElement
from nucleo.widget.form import TEntry

_CORES = {"created": "success", "deleted": "danger", "changed": "info"}


class SystemChangeLogView(ListaDeLog):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar_log("SystemChangeLog", _t("Change Log"))
        self._filtro(_t("Table"), TEntry("tablename"))
        self._filtro(_t("Program"), TEntry("class_name"))
        self._filtro(_t("Login name"), TEntry("login"))
        self._sessao()
        self._periodo()
        self.datagrid.set_group_column("transaction_id", f"{_t('Transaction')}: {{transaction_id}}")
        self.datagrid.enable_popover(_t("Execution trace"), "{log_trace_formatted}")
        self._coluna("logdate", _t("Date"), "center", transformador=momento)
        self._coluna("login", _t("Login name"), "center", transformador=quem_fez)
        self._coluna("tablename", _t("Table"), "center")
        self._coluna("pkvalue", "PK", "center")
        self._coluna("columnname", _t("Column"), "center")
        self._coluna("operation", _t("Operation"), "center", ordena=False, transformador=_operacao)
        self._coluna("oldvalue", _t("Old value"), ordena=False)
        self._coluna("newvalue", _t("New value"), ordena=False)
        self._coluna("class_name", _t("Program"), "center", ordena=False, some_em=1300)
        self._coluna("php_sapi", _t("Origin"), "center", ordena=False, some_em=1500)
        self._coluna("access_ip", "IP", "center", ordena=False, some_em=1500)
        self._montar()


def _operacao(valor: Any) -> TElement:
    return TElement.tag("span", _t(str(valor)), {"class": f"label label-{_CORES.get(valor, 'info')}"})
