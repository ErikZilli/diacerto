"""Quem está fazendo o pedido, no formato das colunas dos logs."""

from __future__ import annotations

import hashlib
from typing import Any

from nucleo.core.contexto import requisicao_atual
from nucleo.core.relogio import agora
from nucleo.registry import TSession

PERSONIFICACAO = "personificacao"  # na sessão: quem abriu a conta de outra pessoa


def hash_da_sessao() -> str | None:
    """O código da sessão vale como senha enquanto ela dura, então o log guarda só o hash dele."""
    if not requisicao_atual().http_method:
        return None
    return hashlib.sha256(TSession.get_id().encode()).hexdigest()


def quem_personifica() -> str | None:
    """O login de quem abriu a conta de outra pessoa, ou None."""
    abriu = TSession.get_value(PERSONIFICACAO)
    return str(abriu["login"]) if abriu else None


def quem() -> dict[str, Any]:
    return {
        "login": TSession.get_value("login"),
        "access_ip": requisicao_atual().ip or None,
        "session_id": hash_da_sessao(),
        "impersonated_by": quem_personifica(),
    }


def quando(data: str = "logdate", prefixo: str = "log") -> dict[str, str]:
    momento = agora()
    return {
        data: momento.strftime("%Y-%m-%d %H:%M:%S"),
        f"{prefixo}_year": momento.strftime("%Y"),
        f"{prefixo}_month": momento.strftime("%m"),
        f"{prefixo}_day": momento.strftime("%d"),
    }


def origem() -> str:
    return "web" if requisicao_atual().http_method else "cli"
