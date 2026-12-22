"""Funções comuns aos modelos do template."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from typing import Any

from app.lib.util.ApplicationTranslator import _t
from nucleo.core.excecoes import NaoEncontradoError
from nucleo.database import TConnection, TFilter, TRepository, TTransaction
from nucleo.registry import TSession
from nucleo.util.std_class import to_text


def onde(classe: Any, **iguais: Any) -> TRepository:
    """`onde(SystemUserGroup, system_user_id=3)`. Lista vira IN.

    O valor é sempre dado: diferente do `where`, um texto que comece com `(SELECT` ou `NOESC:` não vira SQL.
    `classe` pode ser o nome, para dois modelos se citarem sem import circular.
    """
    repositorio = TRepository(classe)
    for coluna, valor in iguais.items():
        operador = "IN" if isinstance(valor, list | tuple | set) else "="
        repositorio.add_filter(TFilter(coluna, operador, valor, literal=True))
    return repositorio


def codigo_do_pedido(param: Any, nome: str = "id") -> int:
    """Código que veio do navegador. Texto que não é número responde 404: o PostgreSQL daria erro."""
    texto = str((param or {}).get(nome) or "")
    if not texto.isdecimal() or len(texto) > 18:
        raise NaoEncontradoError(_t("Record not found"))
    return int(texto)


@contextmanager
def transacao(banco: str) -> Iterator[None]:
    """Usa a transação atual se já for desse banco, mesmo com outro nome; senão abre outra.

    Abrir uma segunda no mesmo banco faria o SQLite esperar por ele mesmo.
    """
    if TTransaction.get() is not None and TTransaction.get_database_info() == TConnection.get_database_info(
        banco
    ):
        yield
        return
    with TTransaction.open(banco):
        yield


def usuario_da_sessao() -> Any:
    return TSession.get_value("userid")


def eh_o_usuario_da_sessao(userid: Any) -> bool:
    """Compara como texto: a chave pode vir número do banco e texto da sessão. Sem usuário, nunca é."""
    atual = usuario_da_sessao()
    return atual is not None and userid is not None and to_text(userid) == to_text(atual)


def data_e_hora(texto: Any) -> str:
    """`2026-12-22 10:30:00` vira `22/12/2026 10:30`."""
    return datetime.fromisoformat(str(texto)).strftime("%d/%m/%Y %H:%M") if texto else ""
