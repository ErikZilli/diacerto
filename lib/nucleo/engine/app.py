"""Rotas do engine, conforme docs/framework/contrato-json.md. Faz o papel do engine.php da origem.

O Núcleo é síncrono, como o banco dele: cada pedido roda em uma thread, com o próprio estado.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import hmac
import json
import logging
import threading
from collections.abc import Callable, Iterable, Iterator, Mapping
from contextlib import contextmanager
from typing import Any
from urllib.parse import urlsplit
from weakref import WeakValueDictionary

from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse, Response
from starlette.datastructures import UploadFile
from starlette.exceptions import HTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from nucleo.core.adianti_application_config import AdiantiApplicationConfig
from nucleo.core.adianti_core_application import AdiantiCoreApplication, codigo_csrf
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.arquivos import arquivo_para_baixar, guardar_envio, tamanho_maximo
from nucleo.core.assinatura import TELA_VENCIDA
from nucleo.core.contexto import Requisicao, devolver_dados, emitir_comando, escopo_requisicao
from nucleo.core.json_contrato import para_json
from nucleo.core.permissao import classe_de_login
from nucleo.engine import rest
from nucleo.registry.session_handler import MemorySessionHandler, SessionHandler
from nucleo.registry.tsession import TSession

_log = logging.getLogger("nucleo.engine")
_t = AdiantiCoreTranslator.translate
COOKIE = "nucleo_sessao"
_CORPO_MAXIMO = 2 * 1024 * 1024
_GRANDE_DEMAIS = "The file exceeds the upload limit"
_ESPERA_DA_SESSAO = 30
_DA_QUERY = ("class", "method", "static")
_CABECALHOS = {
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": "frame-ancestors 'self'",
}


class _Recusado(Exception):
    """Pedido fora do contrato, recusado antes de chegar à página."""

    def __init__(self, status: int, mensagem: str = "Invalid request") -> None:
        super().__init__(mensagem)
        self.status = status


class _LimiteDoCorpo:
    """Conta os bytes do corpo enquanto chegam e para no limite, antes de ocupar memória ou disco.

    Conferir só o Content-Length não basta: quem manda o pedido escreve o que quiser nele.
    """

    def __init__(self, app: ASGIApp) -> None:
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return
        maximo = _maximo_do_envio() if scope["path"].endswith("/engine/upload") else _CORPO_MAXIMO
        recebidos = 0

        async def contar() -> Message:
            nonlocal recebidos
            mensagem = await receive()
            recebidos += len(mensagem.get("body") or b"")
            if recebidos > maximo:
                raise _Recusado(413, _GRANDE_DEMAIS)
            return mensagem

        await self._app(scope, contar, send)


class _Travas:
    """Um pedido por vez em cada sessão, como no PHP. Sem isso, dois pedidos juntos perdem uma escrita."""

    def __init__(self) -> None:
        self._travas: WeakValueDictionary[str, Any] = WeakValueDictionary()
        self._geral = threading.Lock()

    @contextmanager
    def da_sessao(self, session_id: str | None) -> Iterator[None]:
        if not session_id:
            yield
            return
        with self._geral:
            trava = self._travas.setdefault(session_id, _Trava())
        if not trava.lock.acquire(timeout=_ESPERA_DA_SESSAO):
            raise _Recusado(503, "Error")
        try:
            yield
        finally:
            trava.lock.release()


class _Trava:
    def __init__(self) -> None:
        self.lock = threading.Lock()


def criar_app(
    casca: Callable[[], Mapping[str, Any]],
    sessoes: SessionHandler | None = None,
    autenticar_rest: Callable[[str], None] | None = None,
) -> FastAPI:
    """`casca` devolve o que fica em volta das páginas (menu, usuário, empresa), já com a sessão aberta.

    `sessoes` guarda as sessões. O padrão é a memória, que só serve para um processo.
    `autenticar_rest` liga o /rest: recebe o código do pedido e abre a sessão da pessoa (ver engine/rest.py).
    """
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(_LimiteDoCorpo)
    if endereco := urlsplit(str(AdiantiApplicationConfig.get().get("general", {}).get("url") or "")).hostname:
        app.add_middleware(TrustedHostMiddleware, allowed_hosts=[endereco, "localhost", "127.0.0.1"])
    guarda = sessoes or MemorySessionHandler()
    guarda.gc()
    travas = _Travas()

    def executar(
        request: Request, params: Mapping[str, Any], tratar: Callable[[Requisicao], Response]
    ) -> Response:
        """Abre a requisição e a sessão, roda `tratar` e grava a sessão."""
        cookie = request.cookies.get(COOKIE)
        with escopo_requisicao(
            params,
            dict(request.headers),
            str(request.base_url),
            request.url.query,
            request.method,
            # nunca o X-Forwarded-For direto, que qualquer um inventa: o uvicorn só troca este valor quando
            # o pedido vem de um proxy de confiança (--forwarded-allow-ips)
            request.client.host if request.client else "",
        ) as requisicao:
            try:
                with travas.da_sessao(cookie):
                    TSession(guarda, session_id=cookie)
                    AdiantiCoreApplication.verificar_sessao()
                    AdiantiCoreTranslator.set_language(TSession.get_value("user_language"))
                    if request.method == "POST":
                        _exigir_csrf(request)
                    resposta = tratar(requisicao)
                    if TSession.save() and TSession.get_id() != cookie:
                        seguro = str(
                            AdiantiApplicationConfig.get().get("general", {}).get("secure_cookie", "1")
                        )
                        resposta.set_cookie(
                            COOKIE, TSession.get_id(), httponly=True, samesite="lax", secure=seguro != "0"
                        )
            except _Recusado:
                raise
            except Exception as erro:
                requisicao.comandos.clear()
                AdiantiCoreApplication._responder_erro(erro)
                resposta = _json(AdiantiCoreApplication.envelope(), requisicao.status)
        resposta.headers.update(_CABECALHOS)
        return resposta

    def pagina(requisicao: Requisicao) -> Response:
        envelope = AdiantiCoreApplication.run()
        return _json(envelope, requisicao.status)

    @app.post("/engine")
    async def engine_post(request: Request) -> Response:
        _exigir_cabecalho(request)
        corpo = await _ler_corpo(request)
        params = {**corpo["params"], **corpo["form"]}
        for nome in _DA_QUERY:  # só valem os da query string
            params.pop(nome, None)
            if request.query_params.get(nome):
                params[nome] = request.query_params[nome]

        def tratar(requisicao: Requisicao) -> Response:
            requisicao.from_url = corpo["from_url"]
            return pagina(requisicao)

        return await run_in_threadpool(executar, request, params, tratar)

    @app.get("/engine")
    async def engine_get(request: Request) -> Response:
        """Qualquer site pode provocar um GET: vale a regra do link, só leitura."""

        def tratar(requisicao: Requisicao) -> Response:
            requisicao.from_url = True
            return pagina(requisicao)

        return await run_in_threadpool(executar, request, dict(request.query_params), tratar)

    @app.get("/engine/shell")
    async def engine_shell(request: Request) -> Response:
        def tratar(_: Requisicao) -> Response:
            corpo = para_json(_so_o_permitido(dict(casca())))
            if codigo := codigo_csrf(criar=True):
                corpo["csrf_token"] = codigo
            return _json(corpo)

        return await run_in_threadpool(executar, request, {}, tratar)

    @app.post("/engine/upload")
    async def engine_upload(request: Request) -> Response:
        _exigir_cabecalho(request)
        _conferir_tamanho(request, _maximo_do_envio())
        classe = request.query_params.get("class") or ""

        def conferir(_: Requisicao) -> Response:
            AdiantiCoreApplication.exigir_permissao(classe)
            return _json(None)

        # antes de receber o arquivo: quem não pode enviar não ocupa memória nem disco
        recusa = await run_in_threadpool(executar, request, {"class": classe}, conferir)
        if recusa.status_code != 200:
            return recusa
        async with request.form(max_files=1, max_fields=5) as formulario:
            arquivo, nome = formulario.get("file"), formulario.get("name")
            params = _objeto(formulario.get("params") or "{}")
            if not isinstance(arquivo, UploadFile) or not isinstance(nome, str):
                raise _Recusado(400)
            recebido = arquivo

            def tratar(_: Requisicao) -> Response:
                AdiantiCoreApplication.exigir_permissao(classe)
                nome_do_arquivo = recebido.filename or "arquivo"
                devolver_dados(guardar_envio(recebido.file, nome_do_arquivo, nome, params.get("signed")))
                return _json(AdiantiCoreApplication.envelope())

            return await run_in_threadpool(executar, request, {"class": classe}, tratar)

    @app.get("/engine/download")
    async def engine_download(request: Request) -> Response:
        def tratar(_: Requisicao) -> Response:
            caminho, nome = arquivo_para_baixar(request.query_params.get("signed"))
            return FileResponse(caminho, filename=nome, media_type="application/octet-stream")

        return await run_in_threadpool(executar, request, {}, tratar)

    if autenticar_rest is not None:
        rest.registrar(app, autenticar_rest, _ler_objeto)

    @app.exception_handler(_Recusado)
    async def recusado(request: Request, erro: _Recusado) -> Response:
        if request.url.path == rest.ROTA:
            return rest.resposta_de_erro(erro.status, _t(str(erro)))
        return _envelope_de_erro(erro.status, _t(str(erro)))

    @app.exception_handler(HTTPException)
    async def erro_http(request: Request, erro: HTTPException) -> Response:
        if request.url.path == rest.ROTA:
            return rest.resposta_de_erro(erro.status_code, _t("Invalid request"))
        return _envelope_de_erro(erro.status_code, _t("Invalid request"))

    return app


def _so_o_permitido(casca: dict[str, Any]) -> dict[str, Any]:
    """Tira do menu o que a pessoa não pode abrir. Sem permissão para a tela inicial, vai para o login.

    Sem login, saem `user`, `notifications`, `messages` e `toolbar`. O que a casca listar em `public` fica:
    é para demonstração, com dado fictício.
    """

    def pode(acao: Mapping[str, Any] | None) -> bool:
        acao = acao or {}
        return AdiantiCoreApplication.pode_executar(acao.get("class") or "", acao.get("method") or "")

    def filtrar(itens: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
        """Em qualquer nível. Fica o item com ação permitida, com endereço externo ou com algo dentro."""
        ficam = []
        for item in itens:
            dentro = filtrar(item.get("items") or ())
            acao = item.get("action") if pode(item.get("action")) else None
            if acao or dentro or item.get("url"):
                resto = {k: v for k, v in item.items() if k not in ("action", "items")}
                ficam.append(
                    {**resto, **({"action": acao} if acao else {}), **({"items": dentro} if dentro else {})}
                )
        return ficam

    publico = casca.pop("public", None) or ()
    if not TSession.get_value("logged"):
        for nome in ("user", "notifications", "messages", "toolbar"):
            if nome not in publico:
                casca.pop(nome, None)
    usuario = casca.get("user")
    if isinstance(usuario, Mapping) and usuario.get("menu"):
        casca["user"] = {**usuario, "menu": filtrar(usuario["menu"])}
    casca["menu"] = filtrar(casca.get("menu") or ())
    if not pode(casca.get("home")):
        casca["home"] = _primeira_acao(casca["menu"]) or {"class": classe_de_login()}
    return casca


def _primeira_acao(menu: Iterable[Mapping[str, Any]]) -> Any:
    for item in menu:
        if acao := item.get("action") or _primeira_acao(item.get("items") or ()):
            return acao
    return None


def _json(corpo: Any, status: int = 200) -> JSONResponse:
    return JSONResponse(corpo, status)


def _envelope_de_erro(status: int, mensagem: str) -> Response:
    with escopo_requisicao():
        emitir_comando("message", kind="error", text=mensagem)
        resposta = _json(AdiantiCoreApplication.envelope(), status)
    resposta.headers.update(_CABECALHOS)
    return resposta


def _exigir_cabecalho(request: Request) -> None:
    """Outro site não consegue mandar este cabeçalho sem o CORS deixar (proteção contra CSRF)."""
    if request.headers.get("x-requested-with") != "nucleo":
        raise _Recusado(403)


def _exigir_csrf(request: Request) -> None:
    """Quem está logado devolve o código que recebeu na casca ou na última resposta. Vale para todo POST,
    chame a página `validate()` ou não. Aba aberta antes do último login para aqui e pede para recarregar."""
    if not TSession.get_value("logged"):
        return
    enviado, esperado = request.headers.get("x-csrf-token", ""), codigo_csrf() or ""
    if not esperado or not hmac.compare_digest(enviado.encode(), esperado.encode()):
        raise _Recusado(403, TELA_VENCIDA)


def _maximo_do_envio() -> int:
    return tamanho_maximo() + 64 * 1024  # folga para os separadores do multipart


def _conferir_tamanho(request: Request, maximo: int) -> None:
    """Recusa pelo cabeçalho, sem ler o corpo. Quem mente no tamanho cai no `_LimiteDoCorpo`."""
    tamanho = request.headers.get("content-length", "")
    if not tamanho.isdecimal():
        raise _Recusado(411)
    if "transfer-encoding" in request.headers:  # com os dois, o servidor ignora o Content-Length
        raise _Recusado(400)
    if int(tamanho) > maximo:
        raise _Recusado(413, _GRANDE_DEMAIS)


def _objeto(texto: Any) -> dict[str, Any]:
    try:
        valor = json.loads(texto)
    except (ValueError, TypeError, RecursionError):
        raise _Recusado(400) from None
    if not isinstance(valor, dict):
        raise _Recusado(400)
    return valor


async def _ler_objeto(request: Request) -> dict[str, Any]:
    _conferir_tamanho(request, _CORPO_MAXIMO)
    return _objeto(await request.body() or "{}")


async def _ler_corpo(request: Request) -> dict[str, Any]:
    pedido = await _ler_objeto(request)
    params = pedido.get("params") or {}
    formulario = pedido.get("form") or {}
    dados = formulario.get("data") or {} if isinstance(formulario, dict) else None
    if not isinstance(params, dict) or not isinstance(dados, dict):
        raise _Recusado(400)
    return {"params": params, "form": dados, "from_url": bool(pedido.get("from_url"))}
