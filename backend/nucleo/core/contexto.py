"""Estado por requisição.

No PHP cada requisição é um processo novo, então a origem guarda tudo em propriedades estáticas. Aqui
o mesmo processo atende várias requisições em threads, e estado estático vazaria de um usuário para
outro. Por isso todo estado "estático" da origem mora em ContextVar criada por `estado_requisicao`.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any

_estados: list[ContextVar[Any]] = []
_ao_encerrar: list[Callable[[], None]] = []


def estado_requisicao(nome: str) -> ContextVar[Any]:
    """Cria uma variável que começa em None a cada requisição."""
    variavel: ContextVar[Any] = ContextVar(nome, default=None)
    _estados.append(variavel)
    return variavel


def ao_encerrar(funcao: Callable[[], None]) -> None:
    """Registra uma limpeza para o fim de cada requisição (ex.: transação esquecida aberta)."""
    _ao_encerrar.append(funcao)


@dataclass
class Requisicao:
    """Equivale a $_REQUEST, $_SERVER e à saída acumulada do PHP."""

    params: dict[str, Any] = field(default_factory=dict)
    headers: dict[str, str] = field(default_factory=dict)
    url: str = ""
    query_string: str = ""
    http_method: str = ""
    ip: str = ""  # de quem pediu. Vazio na linha de comando
    request_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    comandos: list[dict[str, Any]] = field(default_factory=list)
    from_url: bool = False  # nasceu de um link: só pode ler
    rest: bool = False  # veio pelo /rest, de outro sistema
    status: int = 200
    erros: dict[str, Any] | None = None  # {"form": ..., "fields": {campo: [mensagem]}}
    dados: Any = None  # resposta de serviço, vai em `data`
    titulo: str | None = None
    principal: Any = None  # a página pedida pelo navegador
    manter_tela: bool = False  # responde sem página: só os comandos


_requisicao = estado_requisicao("nucleo_requisicao")


def requisicao_atual() -> Requisicao:
    """Requisição do contexto. Fora do engine (CLI, teste) cria uma vazia."""
    atual = _requisicao.get()
    if atual is None:
        atual = Requisicao()
        _requisicao.set(atual)
    return atual


@contextmanager
def escopo_requisicao(
    params: Mapping[str, Any] | None = None,
    headers: Mapping[str, str] | None = None,
    url: str = "",
    query_string: str = "",
    http_method: str = "",
    ip: str = "",
) -> Iterator[Requisicao]:
    """Abre um estado limpo, como um processo PHP novo, e limpa tudo na saída."""
    tokens = [(variavel, variavel.set(None)) for variavel in _estados]
    requisicao = Requisicao(
        params=dict(params or {}),
        headers={str(k).title(): v for k, v in (headers or {}).items()},
        url=url,
        query_string=query_string,
        http_method=http_method,
        ip=ip,
    )
    _requisicao.set(requisicao)
    try:
        yield requisicao
    finally:
        try:
            for funcao in _ao_encerrar:
                funcao()
        finally:
            for variavel, token in tokens:
                variavel.reset(token)


@contextmanager
def com_params(params: Mapping[str, Any]) -> Iterator[None]:
    """Troca só os parâmetros. Serve para um campo ler a sua linha dentro de uma lista."""
    requisicao = requisicao_atual()
    anteriores = requisicao.params
    requisicao.params = dict(params)
    try:
        yield
    finally:
        requisicao.params = anteriores


def devolver_dados(valor: Any) -> None:
    """Resposta de serviço (busca remota, por exemplo): vai em `data`, sem trocar a tela."""
    requisicao_atual().dados = valor


def emitir_comando(comando: str, **campos: Any) -> None:
    """Acrescenta um comando para o React executar (ver docs/framework/contrato-json.md)."""
    requisicao_atual().comandos.append({"command": comando, **campos})
