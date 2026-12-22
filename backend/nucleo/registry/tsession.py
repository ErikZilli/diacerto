"""Sessão do usuário, guardada no servidor.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import secrets
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from nucleo.core.adianti_application_config import AdiantiApplicationConfig
from nucleo.core.contexto import estado_requisicao
from nucleo.registry.adianti_registry_interface import AdiantiRegistryInterface
from nucleo.registry.session_handler import FileSessionHandler, SessionHandler

# csrf_token é o código do engine; csrf_token_<formulário>, os do BootstrapFormBuilder
PREFIXOS_DE_PROTECAO = ("csrf_token", "assinatura_da_sessao")


@dataclass
class _Sessao:
    handler: SessionHandler | None = None
    guardada: bool = False  # já existe no handler
    id: str = field(default_factory=lambda: secrets.token_urlsafe(32))
    dados: dict[str, Any] = field(default_factory=dict)


_sessao = estado_requisicao("nucleo_sessao")
_contextos = estado_requisicao("nucleo_sessao_contextos")


def _atual() -> _Sessao:
    sessao = _sessao.get()
    if sessao is None:
        sessao = _Sessao()
        _sessao.set(sessao)
    return sessao


class TSession(AdiantiRegistryInterface):
    def __init__(
        self,
        handler: SessionHandler | None = None,
        path: str | Path | None = None,
        session_id: str | None = None,
    ) -> None:
        """Abre a sessão da requisição.

        `session_id` vem do cookie. Um id que o servidor não conhece é descartado e nasce outro, para
        ninguém fixar a sessão de outra pessoa. Sem handler nem path, a sessão dura só a requisição.
        """
        if handler is None and path is not None:
            handler = FileSessionHandler(path)
        sessao = _Sessao(handler=handler)
        if handler is not None and session_id:
            try:
                dados = handler.read(session_id)
            except ValueError:
                dados = None
            if dados is not None:
                sessao.id, sessao.dados, sessao.guardada = session_id, dados, True
        _sessao.set(sessao)

    @classmethod
    def enabled(cls) -> bool:
        _atual()
        return True

    @classmethod
    def get_id(cls) -> str:
        """Identificador para o cookie (session_id do PHP)."""
        return _atual().id

    @classmethod
    def save(cls) -> bool:
        """Grava a sessão no handler. O engine chama no fim da requisição (session_write_close).

        Devolve se há sessão guardada. Sessão vazia não ocupa lugar: visitante e robô não criam arquivo.
        """
        sessao = _atual()
        if sessao.handler is None:
            return False
        if any(sessao.dados.values()):
            sessao.handler.write(sessao.id, sessao.dados)
            sessao.guardada = True
        elif sessao.guardada:
            sessao.handler.destroy(sessao.id)
            sessao.guardada = False
        return sessao.guardada

    @staticmethod
    def with_context(name: str, callback: Callable[[], Any]) -> Any:
        """Roda `callback` com as chaves da sessão isoladas pelo prefixo `name`."""
        token = _contextos.set((*(_contextos.get() or ()), name))
        try:
            return callback()
        finally:
            _contextos.reset(token)

    @staticmethod
    def _chave(var: str) -> str:
        return ".".join((*(_contextos.get() or ()), var))

    @staticmethod
    def _valores() -> dict[str, Any]:
        return _atual().dados.setdefault(AdiantiApplicationConfig.get_application_name(), {})

    @classmethod
    def set_value(cls, key: str, value: Any) -> None:
        cls._valores()[cls._chave(key)] = value

    @classmethod
    def get_value(cls, key: str) -> Any:
        return cls._valores().get(cls._chave(key))

    @classmethod
    def del_value(cls, key: str) -> None:
        cls._valores().pop(cls._chave(key), None)

    @classmethod
    def regenerate(cls) -> None:
        """Troca o identificador, mantendo os dados. Chamar logo depois do login.

        Os códigos de proteção da sessão anterior (CSRF e assinatura) não passam para a nova.
        """
        sessao = _atual()
        valores = cls._valores()
        for chave in [c for c in valores if c.rpartition(".")[2].startswith(PREFIXOS_DE_PROTECAO)]:
            del valores[chave]
        antigo, sessao.id = sessao.id, secrets.token_urlsafe(32)
        if sessao.handler is not None:
            sessao.handler.destroy(antigo)
            sessao.handler.write(sessao.id, sessao.dados)
            sessao.guardada = True

    @classmethod
    def clear(cls) -> None:
        cls.free_session()

    @classmethod
    def free_session(cls) -> None:
        """Esvazia os dados desta aplicação."""
        _atual().dados[AdiantiApplicationConfig.get_application_name()] = {}
