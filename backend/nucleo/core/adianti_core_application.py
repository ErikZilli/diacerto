"""Executa a classe e o método pedidos pelo navegador, pelo REST ou pela linha de comando.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import inspect
import logging
import time
from collections.abc import Callable, Mapping
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit

from nucleo.core.adianti_application_config import AdiantiApplicationConfig
from nucleo.core.adianti_class_map import AdiantiClassMap
from nucleo.core.adianti_core_loader import AdiantiCoreLoader
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.contexto import emitir_comando, estado_requisicao, requisicao_atual
from nucleo.core.excecoes import BancoError, NucleoError

_log = logging.getLogger("nucleo.engine")
_t = AdiantiCoreTranslator.translate
_debug = estado_requisicao("nucleo_debug")
_INTERFACES = {"web": "AdiantiController", "rest": "AdiantiRestService", "cli": "AdiantiJob"}

Parametros = Mapping[str, Any] | None


class AdiantiCoreApplication:
    _router: Callable[[str, bool], str] | None = None
    _action_verification: Callable[..., bool] | None = None

    # --- execução ------------------------------------------------------------------------------------

    @classmethod
    def run(cls, debug: bool | None = None) -> dict[str, Any]:
        """Atende a requisição web do contexto.

        Com `static`, só chama o método e devolve os comandos. Sem, monta a página e devolve o que o
        `show()` dela devolver. Erro vira comando `message`.
        """
        if debug is not None:
            _debug.set(debug)
        requisicao = requisicao_atual()
        cls.filter_input()
        params = requisicao.params
        nome = str(params.get("class") or "")
        inicio = time.perf_counter()
        conteudo = None
        try:
            if nome:
                classe = cls._classe_executavel(nome)
                cls._check_strict_request(classe, "web")
                if params.get("static"):
                    cls._chamar(classe, str(params.get("method") or ""), params)
                else:
                    conteudo = classe(params).show(params)
        except Exception as erro:
            conteudo = None
            emitir_comando("message", kind="error", text=cls._texto_do_erro(erro))
        cls._registrar_requisicao("web", time.perf_counter() - inicio)
        return {"content": conteudo, "commands": requisicao.comandos}

    @classmethod
    def execute(
        cls, class_name: str, method: str, request: Mapping[str, Any], endpoint: str | None = None
    ) -> Any:
        """Chama o método e devolve o retorno dele. Usado pelo REST e pela linha de comando."""
        inicio = time.perf_counter()
        classe = cls._classe_executavel(class_name)
        cls._check_strict_request(classe, endpoint)
        resposta = cls._chamar(classe, method, request)
        cls._registrar_requisicao(endpoint, time.perf_counter() - inicio)
        return resposta

    @staticmethod
    def _classe_executavel(nome: str) -> type[Any]:
        """Só classes da aplicação. Classe do framework e modelo (TRecord) não rodam por requisição."""
        from nucleo.database.trecord import TRecord

        classe = AdiantiCoreLoader.autoload(nome)
        if classe is None:
            raise NucleoError(_t("Class ^1 not found", nome))
        interna = classe.__module__.split(".")[0] == "nucleo"
        if (interna and nome not in AdiantiClassMap.get_allowed_classes()) or issubclass(classe, TRecord):
            raise NucleoError(_t("The internal class ^1 can not be executed", nome))
        return classe

    @staticmethod
    def _chamar(classe: type[Any], metodo: str, request: Mapping[str, Any]) -> Any:
        definido = None if metodo.startswith("_") else inspect.getattr_static(classe, metodo, None)
        if isinstance(definido, staticmethod | classmethod):
            return getattr(classe, metodo)(request)
        if not inspect.isfunction(definido):
            raise NucleoError(_t("Method ^1 not found", f"{classe.__name__}.{metodo}"))
        return getattr(classe(request), metodo)(request)

    @staticmethod
    def _check_strict_request(classe: type[Any], endpoint: str | None) -> None:
        geral = AdiantiApplicationConfig.get().get("general", {})
        interface = _INTERFACES.get(endpoint or "")
        if str(geral.get("strict_request", "0")) in ("1", "True") and interface:
            if interface not in (base.__name__ for base in classe.__mro__):
                raise NucleoError(f"Not implemented {interface}")

    @classmethod
    def _registrar_requisicao(cls, endpoint: str | None, duracao: float) -> None:
        geral = AdiantiApplicationConfig.get().get("general", {})
        if str(geral.get("request_log", "0")) != "1":
            return
        tipos = str(geral.get("request_log_types") or "")
        if endpoint and tipos and endpoint not in tipos.split(","):
            return
        nome = geral.get("request_log_service") or "SystemRequestLogService"
        servico: Any = AdiantiCoreLoader.autoload(nome)
        if servico is None:
            raise NucleoError(_t("Class ^1 not found", nome))
        requisicao_atual().request_id = servico.register(endpoint, duracao)

    @classmethod
    def _texto_do_erro(cls, erro: Exception) -> str:
        """Erro de negócio aparece inteiro. O inesperado vai para o log; na tela, só em modo debug."""
        if isinstance(erro, NucleoError) and not isinstance(erro, BancoError):
            return str(erro)
        codigo = requisicao_atual().request_id
        _log.error("Erro na requisição %s", codigo, exc_info=erro)
        if cls.get_debug_mode():
            return f"{type(erro).__name__}: {erro}"
        return f"{_t('Error')} ({codigo})"

    @staticmethod
    def filter_input() -> None:
        """Apaga texto que o banco leria como SQL: `(SELECT ...` e `NOESC:...`, em qualquer nível."""
        requisicao = requisicao_atual()
        requisicao.params = _filtrar(requisicao.params)

    # --- rota e verificação --------------------------------------------------------------------------

    @classmethod
    def set_router(cls, callback: Callable[[str, bool], str] | None) -> None:
        """Função que troca a query string por endereço amigável."""
        cls._router = callback

    @classmethod
    def get_router(cls) -> Callable[[str, bool], str] | None:
        return cls._router

    @classmethod
    def set_action_verification(cls, callback: Callable[..., bool] | None) -> None:
        """Função que diz se o usuário pode executar uma ação. Os botões consultam ao desenhar."""
        cls._action_verification = callback

    @classmethod
    def get_action_verification(cls) -> Callable[..., bool] | None:
        return cls._action_verification

    # --- navegação (comandos para o React) -----------------------------------------------------------

    @classmethod
    def execute_method(
        cls, class_name: str, method: str | None = None, parameters: Parametros = None
    ) -> None:
        cls.goto_page(class_name, method, parameters)

    @classmethod
    def goto_page(cls, class_name: str, method: str | None = None, parameters: Parametros = None) -> None:
        cls.load_page(class_name, method, parameters)

    @staticmethod
    def load_page(class_name: str, method: str | None = None, parameters: Parametros = None) -> None:
        emitir_comando("load_page", action=_acao(class_name, method, parameters))

    @staticmethod
    def load_page_simple(class_name: str, method: str | None = None, parameters: Parametros = None) -> None:
        """Abre a página sem gravar no histórico do navegador."""
        acao = {**_acao(class_name, method, parameters), "register_state": False}
        emitir_comando("load_page", action=acao)

    @staticmethod
    def load_page_url(query: str) -> None:
        """Abre a página de um endereço no formato `?class=X&method=y&id=1`."""
        params = dict(parse_qsl(urlsplit(query).query, keep_blank_values=True))
        emitir_comando("load_page", action=_acao(params.pop("class", ""), params.pop("method", None), params))

    @staticmethod
    def post_exec(class_name: str, method: str | None = None, parameters: Parametros = None) -> None:
        emitir_comando("load_page", action={**_acao(class_name, method, parameters), "post": True})

    @staticmethod
    def post_data(
        form_name: str, class_name: str, method: str | None = None, parameters: Parametros = None
    ) -> None:
        """Manda os dados de um formulário da tela para o método."""
        limpos = {k: v for k, v in (parameters or {}).items() if k not in ("class", "method")}
        acao = {**_acao(class_name, method, limpos), "post": True}
        emitir_comando("load_page", action=acao, form=form_name)

    @classmethod
    def build_http_query(
        cls, class_name: str, method: str | None = None, parameters: Parametros = None
    ) -> str:
        """Endereço da página, passando pela rota amigável se houver."""
        acao = _acao(class_name, method, parameters)
        base = urlencode({"class": class_name, **({"method": method} if method else {})})
        endereco = cls._router(base, True) if cls._router else f"/?{base}"
        if not acao["params"]:
            return endereco
        separador = "&" if "?" in endereco else "?"
        return endereco + separador + urlencode(acao["params"], doseq=True)

    @staticmethod
    def reload() -> None:
        emitir_comando("reload")

    # --- informações da requisição -------------------------------------------------------------------

    @staticmethod
    def get_headers() -> dict[str, str]:
        return requisicao_atual().headers

    @staticmethod
    def get_request_id() -> str:
        return requisicao_atual().request_id

    @staticmethod
    def get_debug_mode() -> bool:
        debug = _debug.get()
        return AdiantiApplicationConfig.is_debug() if debug is None else debug

    @staticmethod
    def get_system_url() -> str:
        """Endereço base do sistema, informado pelo engine ao abrir a requisição."""
        return requisicao_atual().url.rstrip("/")


def _acao(class_name: str, method: str | None, parameters: Parametros) -> dict[str, Any]:
    """Ação no formato do contrato JSON. Guarda de onde veio em previous_class e previous_method."""
    params = {k: v for k, v in (parameters or {}).items() if k != "static"}
    origem_classe, origem_metodo = params.pop("class", None), params.pop("method", None)
    if origem_classe and origem_classe != class_name:
        params["previous_class"] = origem_classe
    if origem_metodo and origem_metodo != method:
        params["previous_method"] = origem_metodo
    return {"class": class_name, "method": method, "params": params, "static": False, "post": False}


def _filtrar(valor: Any) -> Any:
    if isinstance(valor, dict):
        return {chave: _filtrar(item) for chave, item in valor.items()}
    if isinstance(valor, list):
        return [_filtrar(item) for item in valor]
    if isinstance(valor, str) and valor.upper().startswith(("(SELECT", "NOESC:")):
        return ""
    return valor
