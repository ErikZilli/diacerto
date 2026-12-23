"""Requisição atendida pelo sistema.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.database import TRecord


class SystemRequestLog(TRecord):
    TABLENAME = "system_request_log"
    PRIMARYKEY = "id"
    IDPOLICY = "serial"

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        super().__init__(id, call_object_load)
        for coluna in (
            "endpoint",
            "logdate",
            "log_year",
            "log_month",
            "log_day",
            "session_id",
            "login",
            "access_ip",
            "impersonated_by",
            "class_name",
            "class_method",
            "http_host",
            "server_port",
            "request_uri",
            "request_method",
            "query_string",
            "request_headers",
            "request_body",
            "request_duration",
            "response_status",
        ):
            self.add_attribute(coluna)

    def get_class_method_formatted(self) -> str:
        return f"::{self.class_method}()" if self.class_method else ""
