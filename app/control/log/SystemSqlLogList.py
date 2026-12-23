"""Comandos que gravaram no banco.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import re
from itertools import islice
from typing import Any

from app.lib.control.log.lista_de_log import TIPOS, ListaDeLog, momento, quem_fez
from app.lib.util.ApplicationTranslator import _t
from nucleo.widget.base import TElement
from nucleo.widget.form import TEntry

_MAXIMO_DE_CORES = 200
_PEDACOS = re.compile(
    r"(?P<texto>'(?:[^']|'')*')|(?P<numero>\b\d+(?:\.\d+)?\b)|(?P<palavra>\b(?:SELECT|FROM|WHERE|INSERT|INTO|"
    r"VALUES|UPDATE|SET|DELETE|AND|OR|NOT|NULL|IN|IS|LIKE|BETWEEN|JOIN|INNER|LEFT|ON|AS|ORDER|GROUP|BY|"
    r"LIMIT|OFFSET|RETURNING|CREATE|ALTER|DROP|TABLE)\b)",
    re.IGNORECASE,
)


class SystemSqlLogList(ListaDeLog):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar_log("SystemSqlLog", _t("SQL Log"))
        self._filtro(_t("Login name"), TEntry("login"))
        self._filtro(_t("Program"), TEntry("class_name"))
        self._filtro(_t("Database"), TEntry("database_name"))
        self._filtro("SQL", TEntry("sql_command"))
        self._sessao()
        self._filtro(_t("Request"), TEntry("request_id"), "=")
        self._periodo()
        self.datagrid.enable_popover(_t("Execution trace"), "{log_trace_formatted}")
        self._coluna("id", "Id", "center", 70)
        self._coluna("logdate", _t("Date"), "center", transformador=momento)
        self._coluna("login", _t("Login name"), "center", transformador=quem_fez)
        self._coluna("database_name", _t("Database"), "center", some_em=820)
        self._coluna("sql_command", "SQL", ordena=False, transformador=_comando)
        self._coluna("class_name", _t("Program"), "center", ordena=False, some_em=1100)
        self._coluna("php_sapi", _t("Origin"), "center", ordena=False, some_em=1300)
        self._coluna("access_ip", "IP", "center", ordena=False, some_em=1300)
        self._montar()

    def filter_request(self, param: Any = None) -> None:
        """Chega do log de requisições: só os comandos daquela."""
        self.on_search(param)


def _comando(valor: Any) -> TElement:
    tipo = str(valor or "").lstrip()[:6].upper()
    texto = TElement("span")
    if tipo in TIPOS:
        texto.add(TElement.tag("span", tipo, {"class": f"label label-{TIPOS[tipo]}"}), " ")
    return _colorir(str(valor or ""), texto)


def _colorir(comando: str, dentro: TElement) -> TElement:
    """Palavras, textos e números com as cores do código fonte. Comando enorme fica colorido só no começo."""
    fim = 0
    for achado in islice(_PEDACOS.finditer(comando), _MAXIMO_DE_CORES):
        dentro.add(comando[fim : achado.start()])
        dentro.add(TElement.tag("span", achado[0], {"class": f"cod-{achado.lastgroup}"}))
        fim = achado.end()
    dentro.add(comando[fim:])
    return dentro
