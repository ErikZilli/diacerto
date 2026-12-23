"""Segurança das contas: entradas bloqueadas, trocas de senha e segundo fator. Não existe na origem."""

from __future__ import annotations

from typing import Any

from app.lib.control.log.lista_de_log import ListaDeLog, momento, quem_fez
from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemUser import SystemUser
from app.service.log.SystemAuthLogService import AuthEvent
from nucleo.database import TTransaction
from nucleo.widget.base import TElement
from nucleo.widget.form import TCombo
from nucleo.widget.wrapper import TDBUniqueSearch

EVENTOS = {
    AuthEvent.LOGIN_BLOCKED: ("Login blocked", "danger"),
    AuthEvent.PASSWORD_CHANGED: ("Password changed", "info"),
    AuthEvent.EMAIL_CHANGED: ("E-mail changed", "info"),
    AuthEvent.TWO_FACTOR_ON: ("Two factor authentication turned on", "success"),
    AuthEvent.TWO_FACTOR_OFF: ("Two factor authentication turned off", "warning"),
    AuthEvent.TABLE_OPENED: ("Table opened", "warning"),
    AuthEvent.TOKEN_CREATED: ("REST access code created", "info"),
    AuthEvent.TOKEN_REVOKED: ("REST access code revoked", "warning"),
}


class SystemAuthLogList(ListaDeLog):
    _busca_rapida = None  # a tabela guarda ids, e o nome está em outro banco

    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar_log("SystemAuthLog", _t("Security Log"))
        evento = TCombo("event")
        evento.add_items({nome.value: _t(texto) for nome, (texto, _) in EVENTOS.items()})
        self._filtro(_t("Event"), evento, "=")
        self._filtro(
            _t("User"),
            TDBUniqueSearch("system_user_id", "permission", "SystemUser", "id", "name", "name"),
            "=",
        )
        self._periodo()
        with TTransaction.open("permission"):
            self._logins = {
                str(id): login for id, login in SystemUser.get_indexed_array("id", "login").items()
            }
        self._coluna("id", "Id", "center", 70)
        self._coluna("logdate", _t("Date"), "center", transformador=momento)
        self._coluna("event", _t("Event"), transformador=_evento)
        self._coluna("system_user_id", _t("Account"), transformador=self._login)
        self._coluna("by_user_id", _t("Done by"), some_em=820, transformador=self._quem_fez)
        self._coluna("detail", _t("Detail"), some_em=820)
        self._coluna("access_ip", "IP", "center", some_em=820)
        self._montar()

    def _quem_fez(self, id: Any, registro: Any) -> Any:
        return quem_fez(self._login(id), registro)

    def _login(self, id: Any) -> str:
        return str(self._logins.get(str(id), f"#{id}")) if id is not None else "-"


def _evento(valor: Any) -> TElement:
    texto, cor = EVENTOS.get(valor, (str(valor), "info"))
    return TElement.tag("span", _t(texto), {"class": f"label label-{cor}"})
