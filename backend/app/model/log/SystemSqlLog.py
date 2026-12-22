"""Comando SQL executado.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.model.log.rastro import rastro_formatado
from nucleo.database import TRecord
from nucleo.widget.base import TElement


class SystemSqlLog(TRecord):
    TABLENAME = "system_sql_log"
    PRIMARYKEY = "id"
    IDPOLICY = "serial"

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        super().__init__(id, call_object_load)
        for coluna in (
            "logdate",
            "log_year",
            "log_month",
            "log_day",
            "login",
            "database_name",
            "sql_command",
            "statement_type",
            "access_ip",
            "impersonated_by",
            "transaction_id",
            "log_trace",
            "session_id",
            "class_name",
            "php_sapi",
            "request_id",
        ):
            self.add_attribute(coluna)

    def get_log_trace_formatted(self) -> TElement:
        return rastro_formatado(self.log_trace)
