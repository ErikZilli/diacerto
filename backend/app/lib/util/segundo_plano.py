"""Trabalho que a pessoa não espera, uma tarefa por vez, no mesmo processo.

Não serve para o que não pode se perder: se o servidor parar, o que estava na fila some.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from typing import Any

from app.lib.util.ApplicationTranslator import ApplicationTranslator
from nucleo.core.contexto import escopo_requisicao, requisicao_atual
from nucleo.core.relogio import definir_relogio, relogio_atual

_log = logging.getLogger("app.segundo_plano")
_fila = ThreadPoolExecutor(1, thread_name_prefix="segundo-plano")
_andamento: set[Future[None]] = set()


def depois(funcao: Callable[..., Any], *args: Any) -> None:
    """Roda `funcao(*args)` em outra linha de execução. Ela vê o endereço e o idioma de quem pediu, e não a
    sessão nem a transação."""
    futuro = _fila.submit(
        _rodar, funcao, args, requisicao_atual().ip, ApplicationTranslator.get_language(), relogio_atual()
    )
    _andamento.add(futuro)
    futuro.add_done_callback(_andamento.discard)


def esperar() -> None:
    """Até a fila esvaziar. Para testes."""
    for futuro in list(_andamento):
        futuro.result()


def _rodar(funcao: Callable[..., Any], args: tuple[Any, ...], ip: str, idioma: str, relogio: Any) -> None:
    try:
        with escopo_requisicao(ip=ip):
            ApplicationTranslator.set_language(idioma)
            definir_relogio(relogio)
            funcao(*args)
    except Exception:
        _log.exception("Falha em segundo plano: %s", getattr(funcao, "__name__", funcao))
