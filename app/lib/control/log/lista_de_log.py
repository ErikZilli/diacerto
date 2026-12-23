"""O que toda lista de log tem: do mais novo para o mais antigo, por período, e sem apagar nada.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Any

from app.lib.control.lista import ListaDoTemplate
from app.lib.util.ApplicationTranslator import _t
from nucleo.core.excecoes import NucleoError
from nucleo.widget.form import TDateTime, TEntry

TIPOS = {"INSERT": "success", "DELETE": "danger", "UPDATE": "info"}


class ListaDeLog(ListaDoTemplate):
    _busca_rapida: str | None = "login"

    def _preparar_log(self, modelo: str, titulo: str) -> None:
        self._preparar("log", modelo, titulo, "id", "desc")

    def _periodo(self, coluna: str = "logdate") -> None:
        for nome, rotulo, operador, segundo in (
            ("start_date", _t("Start date"), ">=", ":00"),
            ("end_date", _t("End date"), "<=", ":59"),  # o minuto escolhido entra inteiro
        ):
            campo = TDateTime(nome)
            campo.set_mask("dd/mm/yyyy hh:ii")
            campo.set_database_mask("yyyy-mm-dd hh:ii")
            self._filtro(rotulo, campo, operador, coluna, _com_segundos(segundo))

    def _sessao(self, coluna: str = "session_id") -> None:
        self._filtro(_t("Session"), TEntry(coluna), "=")

    def filter_session(self, param: Any = None) -> None:
        """Chega do log de acesso: só o que aconteceu naquela sessão."""
        self.on_search(param)

    def delete(self, param: Any = None) -> None:
        raise NucleoError(_t("Permission denied"))

    on_delete = on_delete_collection = delete_collection = delete


def _com_segundos(segundo: str) -> Callable[[Any], str]:
    return lambda valor: f"{valor}{segundo}"


def momento(valor: Any) -> str:
    """`2026-12-22 10:30:05` vira `22/12/2026 10:30:05`."""
    return datetime.fromisoformat(str(valor)).strftime("%d/%m/%Y %H:%M:%S") if valor else ""


def quem_fez(login: Any, registro: Any) -> Any:
    """Com o nome de quem estava usando a conta, se não era a própria pessoa."""
    return f"{login} ({registro.impersonated_by})" if registro.impersonated_by else login
