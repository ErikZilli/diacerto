"""Entrada de outros sistemas: troca login e senha por um código de acesso (token) com prazo.

    POST /rest?class=ApplicationAuthenticationRestService&method=get_token
    {"login": "ana", "password": "..."}

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from urllib.parse import parse_qs

from app.lib.util.ApplicationTranslator import _t
from app.service.auth.ApplicationAuthenticationService import TOKEN_DO_REST, ApplicationAuthenticationService
from app.service.auth.SystemRestTokenService import SystemRestTokenService
from nucleo.core.contexto import requisicao_atual
from nucleo.core.excecoes import NaoAutenticadoError, PedidoInvalidoError
from nucleo.registry import TSession
from nucleo.service import AdiantiRestService

_DO_CORPO = ("login", "password", "code")


class ApplicationAuthenticationRestService(AdiantiRestService):
    """É a única classe do REST que atende sem código (`rest.public_classes`)."""

    @staticmethod
    def get_token(param: Mapping[str, Any]) -> dict[str, str]:
        """`login`, `password`, `code` (de quem usa duas etapas) e `unit_id` (de quem tem várias unidades).

        Só no corpo do pedido: o endereço fica gravado em log de servidor e de proxy. Na origem a senha vai
        no endereço.
        """
        if set(_DO_CORPO) & parse_qs(requisicao_atual().query_string, keep_blank_values=True).keys():
            raise PedidoInvalidoError(_t("Send login and password in the request body, not in the address"))
        login, senha, segundo_fator = (str(param.get(nome) or "") for nome in _DO_CORPO)
        codigo, vence = ApplicationAuthenticationService.create_token(
            login, senha, segundo_fator, param.get("unit_id")
        )
        return {"token": codigo, "expires_at": vence.isoformat(timespec="seconds")}

    @staticmethod
    def revoke_token(param: Mapping[str, Any]) -> int:
        """O código usado neste pedido deixa de valer."""
        return SystemRestTokenService.revoke(_pessoa(), TSession.get_value(TOKEN_DO_REST))

    @staticmethod
    def revoke_all_tokens(param: Mapping[str, Any]) -> int:
        """Todos os códigos da pessoa deixam de valer. Devolve quantos eram."""
        return SystemRestTokenService.revoke(_pessoa())


def _pessoa() -> Any:
    if not TSession.get_value("logged") or not TSession.get_value(TOKEN_DO_REST):
        raise NaoAutenticadoError(_t("Your session has expired"))
    return TSession.get_value("userid")
