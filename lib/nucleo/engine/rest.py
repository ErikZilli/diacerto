"""Ponto REST, para outros sistemas. Faz o papel do rest.php da origem (o modelo `rest-secure.php.dist`).

    GET|POST|PUT|PATCH|DELETE /rest?class=Servico&method=metodo
    Authorization: Bearer <código>

Responde `{"status": "success"|"error", "data": ...}`, como na origem, com o código HTTP certo. Não usa cookie
nem a sessão do navegador: nenhum site consegue pedir em nome de quem está logado.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import logging
import math
import sqlite3
import threading
import time
from collections import deque
from collections.abc import Awaitable, Callable
from contextlib import suppress
from typing import Any

import psycopg
from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse, Response

from nucleo.core.adianti_application_config import AdiantiApplicationConfig
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.contexto import escopo_requisicao, requisicao_atual
from nucleo.core.excecoes import (
    BancoError,
    MuitosPedidosError,
    NaoAutenticadoError,
    NaoEncontradoError,
    NucleoError,
    PedidoInvalidoError,
    PermissaoNegadaError,
)
from nucleo.core.json_contrato import para_json
from nucleo.core.permissao import classe_publica, pode_abrir_por_link
from nucleo.core.rede import rede_de
from nucleo.registry.tsession import TSession
from nucleo.service.adianti_rest_service import AdiantiRestService

_log = logging.getLogger("nucleo.engine")
_t = AdiantiCoreTranslator.translate
ROTA = "/rest"
_JANELA = 60.0
_CABECALHOS = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}


class LimiteDePedidos:
    """Pedidos de cada um no último minuto. Fica na memória: com vários processos, cada um conta os seus."""

    def __init__(self, tempo: Callable[[], float] = time.monotonic) -> None:
        self._tempo = tempo
        self._pedidos: dict[str, deque[float]] = {}
        self._trava = threading.Lock()
        self._faxina = tempo()

    def conferir(self, chave: str, maximo: int) -> None:
        """Conta o pedido, ou recusa. O recusado não conta. Zero: sem limite."""
        if maximo <= 0:
            return
        with self._trava:
            momento = self._tempo()
            if momento - self._faxina >= _JANELA:  # senão a lista de endereços só cresceria
                self._faxina = momento
                self._pedidos = {k: v for k, v in self._pedidos.items() if v[-1] > momento - _JANELA}
            fila = self._pedidos.setdefault(chave, deque())
            while fila and fila[0] <= momento - _JANELA:
                fila.popleft()
            if len(fila) >= maximo:
                espera = max(1, math.ceil(fila[0] + _JANELA - momento))
                raise MuitosPedidosError(_t("Too many requests. Try again in ^1 second(s)", espera), espera)
            fila.append(momento)


def registrar(
    app: FastAPI,
    autenticar: Callable[[str], None],
    ler_objeto: Callable[[Request], Awaitable[dict[str, Any]]],
) -> None:
    """`autenticar` recebe o código e abre a sessão da pessoa, só para este pedido, ou lança
    NaoAutenticadoError. `ler_objeto` lê o corpo em JSON."""
    limite = LimiteDePedidos()

    @app.api_route(ROTA, methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
    async def rest(request: Request) -> Response:
        if str(_opcoes().get("enabled", "1")) != "1":
            return resposta_de_erro(404, _t("Invalid request"))
        ip = request.client.host if request.client else ""
        try:  # antes de ler o corpo
            limite.conferir(f"ip:{rede_de(ip)}", _maximo("requests_per_minute_per_address", 300))
        except MuitosPedidosError as erro:
            return resposta_de_erro(429, str(erro), erro.espera)
        tem_corpo = (
            request.headers.get("content-length", "0") != "0" or "transfer-encoding" in request.headers
        )
        corpo = await ler_objeto(request) if tem_corpo else {}
        # a classe e o método do endereço valem mais: são os que aparecem no log do servidor
        params = {**corpo, **dict(request.query_params)}
        return await run_in_threadpool(atender, request, params, ip)

    def atender(request: Request, params: dict[str, Any], ip: str) -> Response:
        with escopo_requisicao(
            params, dict(request.headers), str(request.base_url), request.url.query, request.method, ip
        ) as requisicao:
            requisicao.rest = True
            inicio = time.perf_counter()
            try:
                classe = _texto(params.get("class"))
                metodo = _texto(params.get("method")) or "handle"
                requisicao.params["method"] = metodo
                if codigo := _codigo(request):
                    autenticar(codigo)
                    limite.conferir(
                        f"pessoa:{TSession.get_value('userid')}", _maximo("requests_per_minute", 60)
                    )
                elif not classe_publica(classe):
                    raise NaoAutenticadoError(_t("Authorization error"))
                _exigir_servico(classe, metodo)
                dados = AdiantiCoreApplication.execute(classe, metodo, requisicao.params, "rest")
                return _responder(200, "success", para_json(dados))
            except Exception as erro:
                requisicao.status = _status(erro)
                _registrar_recusa(time.perf_counter() - inicio)
                if isinstance(erro, BancoError) and requisicao.status != 500:
                    texto = _t("The database refused the data. Check the values and what depends on them")
                else:
                    texto = AdiantiCoreApplication._texto_do_erro(erro)
                return resposta_de_erro(
                    requisicao.status, texto, erro.espera if isinstance(erro, MuitosPedidosError) else None
                )


def _registrar_recusa(duracao: float) -> None:
    """Quem testa senha, código ou permissão também aparece no log de requisições. Só não entra quem passou do
    limite do endereço: gravar cada pedido dele encheria o banco. Falha aqui não troca a resposta."""
    try:
        # recusado cedo, o pedido ainda não passou pelo filtro, e um `(SELECT` iria para o banco como SQL
        with suppress(PedidoInvalidoError):  # o que não vira UTF-8 sai do pedido, e a linha fica sem ele
            AdiantiCoreApplication.filter_input()
        AdiantiCoreApplication._registrar_requisicao("rest", duracao)
    except Exception:
        _log.exception("O pedido recusado não entrou no log de requisições")


def resposta_de_erro(status: int, mensagem: str, espera: int | None = None) -> Response:
    resposta = _responder(status, "error", mensagem)
    if status == 401:
        resposta.headers["WWW-Authenticate"] = "Bearer"
    if espera is not None:
        resposta.headers["Retry-After"] = str(espera)
    return resposta


def _responder(status: int, situacao: str, dados: Any) -> Response:
    return JSONResponse({"status": situacao, "data": dados}, status, _CABECALHOS)


def _exigir_servico(classe: str, metodo: str) -> None:
    """Só classe feita para o REST. Uma tela tem a permissão da pessoa, mas não foi pensada para isto.

    A permissão vem antes: quem não pode nem descobre se a classe existe.
    """
    AdiantiCoreApplication.exigir_permissao(classe, metodo)
    servico = AdiantiCoreApplication._classe_executavel(classe)
    if not issubclass(servico, AdiantiRestService):
        raise NaoEncontradoError(_t("Class ^1 not found", classe))
    if requisicao_atual().http_method == "GET" and metodo != "handle":
        # programas no caminho repetem e guardam um GET: ele só lê. `handle` já escolhe pelo método HTTP
        if not pode_abrir_por_link(servico, metodo):
            raise PedidoInvalidoError(_t("This method changes data: use POST"))


def _codigo(request: Request) -> str:
    cabecalho = request.headers.get("authorization", "")
    if not cabecalho:
        return ""
    tipo, _, codigo = cabecalho.partition(" ")
    if tipo.lower() != "bearer" or not codigo.strip():
        raise NaoAutenticadoError(_t("Authorization error"))
    return codigo.strip()


def _texto(valor: Any) -> str:
    if valor is not None and not isinstance(valor, str):
        raise PedidoInvalidoError(_t("Invalid request"))
    return valor or ""


def _status(erro: Exception) -> int:
    if isinstance(erro, BancoError):
        causa = erro.__cause__
        if isinstance(causa, sqlite3.IntegrityError | psycopg.IntegrityError):
            return 409  # repetido, ou outro registro depende dele
        return 400 if isinstance(causa, psycopg.DataError) else 500
    for tipo, status in (
        (MuitosPedidosError, 429),
        (NaoAutenticadoError, 401),
        (PermissaoNegadaError, 403),
        (NaoEncontradoError, 404),
        (NucleoError, 400),
    ):
        if isinstance(erro, tipo):
            return status
    return 500


def _opcoes() -> dict[str, Any]:
    opcoes: dict[str, Any] = AdiantiApplicationConfig.get().get("rest") or {}
    return opcoes


def _maximo(nome: str, padrao: int) -> int:
    return int(_opcoes().get(nome, padrao))
