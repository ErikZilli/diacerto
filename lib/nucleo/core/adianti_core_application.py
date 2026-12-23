"""Executa a classe e o método pedidos pelo navegador, pelo REST ou pela linha de comando.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import inspect
import logging
import secrets
import time
from collections.abc import Callable, Mapping
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit

from nucleo.core.adianti_application_config import AdiantiApplicationConfig
from nucleo.core.adianti_class_map import AdiantiClassMap
from nucleo.core.adianti_core_loader import AdiantiCoreLoader
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.contexto import Requisicao, emitir_comando, estado_requisicao, requisicao_atual
from nucleo.core.excecoes import (
    BancoError,
    NaoAutenticadoError,
    NaoEncontradoError,
    NucleoError,
    PedidoInvalidoError,
    PermissaoNegadaError,
    ValidacaoError,
)
from nucleo.core.json_contrato import para_json
from nucleo.core.permissao import (
    classe_de_login,
    metodo_publico,
    permissao_da_sessao,
    permissoes_exigidas,
    pode_abrir_por_link,
)

_log = logging.getLogger("nucleo.engine")
_t = AdiantiCoreTranslator.translate
_debug = estado_requisicao("nucleo_debug")
VERSAO_DO_CONTRATO = 1
_INTERFACES = {"web": "AdiantiController", "rest": "AdiantiRestService", "cli": "AdiantiJob"}

Parametros = Mapping[str, Any] | None


def _recebe_o_pedido(classe: type[Any], metodo: str) -> bool:
    """Todo método da tela aceita ser chamado só com os parâmetros do pedido."""
    funcao = getattr(classe, metodo)
    antes = () if inspect.ismethod(funcao) else (None,)  # o self de um método comum
    if isinstance(inspect.getattr_static(classe, metodo), staticmethod):
        antes = ()
    try:
        inspect.signature(funcao).bind(*antes, {})
    except TypeError:
        return False
    return True


class AdiantiCoreApplication:
    _router: Callable[[str, bool], str] | None = None
    _action_verification: Callable[..., bool] | None = None
    _session_verification: Callable[..., Any] | None = None

    # --- execução ------------------------------------------------------------------------------------

    @classmethod
    def run(cls, debug: bool | None = None) -> dict[str, Any]:
        """Atende a requisição web do contexto e devolve o envelope do contrato JSON.

        O código HTTP fica em `requisicao_atual().status`.
        """
        if debug is not None:
            _debug.set(debug)
        requisicao = requisicao_atual()
        inicio = time.perf_counter()
        pagina = None
        try:
            cls.filter_input()
            pagina = cls._atender(requisicao)
        except Exception as erro:
            cls._responder_erro(erro)
        if requisicao.erros or requisicao.status != 200 or requisicao.manter_tela:
            # a tela atual fica, com o título dela e o que o usuário digitou
            pagina = requisicao.titulo = None
        cls._registrar_requisicao("web", time.perf_counter() - inicio)
        return cls.envelope(pagina)

    @classmethod
    def envelope(cls, pagina: dict[str, Any] | None = None) -> dict[str, Any]:
        requisicao = requisicao_atual()
        if pagina is None and requisicao.titulo is not None:
            emitir_comando("script", function="set_page_title", args=[requisicao.titulo])
        envelope = {
            "version": VERSAO_DO_CONTRATO,
            "request_id": requisicao.request_id,
            "page": pagina,
            "commands": para_json(requisicao.comandos),
            "errors": para_json(requisicao.erros),
        }
        if codigo := codigo_csrf(criar=True):
            envelope["csrf_token"] = codigo
        if requisicao.dados is not None:
            envelope["data"] = para_json(requisicao.dados)
        return envelope

    @classmethod
    def _atender(cls, requisicao: Requisicao) -> dict[str, Any] | None:
        params = requisicao.params
        nome, metodo = str(params.get("class") or ""), str(params.get("method") or "")
        # a permissão vem antes de procurar a classe: quem não pode nem descobre se ela existe
        cls.exigir_permissao(nome, metodo)
        classe = cls._classe_executavel(nome)
        cls._check_strict_request(classe, "web")
        if metodo:
            cls._exigir_metodo(classe, metodo)
        if requisicao.from_url and not pode_abrir_por_link(classe, metodo):
            raise PermissaoNegadaError(_t("This action can not be opened by a link"))
        if params.get("static"):
            cls._chamar(classe, metodo, params)
            return None
        abertura = getattr(classe, "_metodo_de_abertura", None)
        if abertura:  # a lista carrega ao ser desenhada, com qualquer método
            cls.exigir_permissao(nome, abertura)
        objeto = classe(params)
        if not callable(getattr(objeto, "show", None)):
            raise NaoEncontradoError(_t("Method ^1 not found", f"{nome}.show"))
        requisicao.principal = objeto
        arvore = objeto.show(params)
        informacoes = objeto.get_page_info() if hasattr(objeto, "get_page_info") else {}
        return para_json({"class": nome, "title": requisicao.titulo, **informacoes, "tree": arvore})

    @classmethod
    def execute(
        cls, class_name: str, method: str, request: Mapping[str, Any], endpoint: str | None = None
    ) -> Any:
        """Chama o método e devolve o retorno dele. Usado pelo REST e pela linha de comando.

        Vale tudo o que vale para o navegador: permissão, método exigido e filtro de entrada. Só a linha de
        comando (`cli`) dispensa: quem está nela já tem acesso ao servidor.
        """
        inicio = time.perf_counter()
        da_rede = endpoint != "cli"
        if da_rede:
            cls.exigir_permissao(class_name, method)
            cls.filter_input()
            request = _filtrar(dict(request))
        classe = cls._classe_executavel(class_name)
        if da_rede:
            cls._exigir_metodo(classe, method)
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
            raise NaoEncontradoError(_t("Class ^1 not found", nome))
        interna = classe.__module__.split(".")[0] == "nucleo"
        if (interna and nome not in AdiantiClassMap.get_allowed_classes()) or issubclass(classe, TRecord):
            raise NaoEncontradoError(_t("The internal class ^1 can not be executed", nome))
        return classe

    @classmethod
    def _exigir_metodo(cls, classe: type[Any], metodo: str) -> None:
        if not metodo_publico(classe, metodo):
            raise NaoEncontradoError(_t("Method ^1 not found", f"{classe.__name__}.{metodo}"))
        if not _recebe_o_pedido(classe, metodo):  # função de apoio, para o Python e não para a tela
            raise PermissaoNegadaError(_t("Permission denied"))
        for exigida in permissoes_exigidas(classe, metodo):  # delete pede a permissão de on_delete
            cls.exigir_permissao(classe.__name__, exigida)

    @classmethod
    def _chamar(cls, classe: type[Any], metodo: str, request: Mapping[str, Any]) -> Any:
        if not metodo_publico(classe, metodo):
            raise NaoEncontradoError(_t("Method ^1 not found", f"{classe.__name__}.{metodo}"))
        if isinstance(inspect.getattr_static(classe, metodo), staticmethod | classmethod):
            return getattr(classe, metodo)(request)
        return getattr(classe(request), metodo)(request)

    # --- permissão -----------------------------------------------------------------------------------

    @classmethod
    def pode_executar(cls, class_name: str, method: str = "") -> bool:
        """Regra registrada em set_action_verification ou, sem ela, a da sessão. Na dúvida, não pode."""
        regra = cls._action_verification or permissao_da_sessao
        return bool(regra(class_name, method))

    @classmethod
    def exigir_permissao(cls, class_name: str, method: str = "") -> None:
        if class_name and cls.pode_executar(class_name, method):
            return
        from nucleo.registry.tsession import TSession

        if not TSession.get_value("logged"):
            raise NaoAutenticadoError(_t("Your session has expired"))
        _log.warning("Permissão negada: %s.%s", class_name, method)
        raise PermissaoNegadaError(_t("Permission denied"))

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
    def _responder_erro(cls, erro: Exception) -> None:
        requisicao = requisicao_atual()
        requisicao.dados = None
        if isinstance(erro, ValidacaoError) and erro.campos:
            requisicao.erros = {"form": erro.form, "fields": erro.campos}
            return
        if isinstance(erro, NaoAutenticadoError):
            requisicao.status = 401
            # quem abriu um endereço volta para ele depois de entrar
            origem = requisicao.params if requisicao.from_url else None
            emitir_comando("load_page", action=_acao(classe_de_login(), None, origem))
            return
        if isinstance(erro, PedidoInvalidoError):
            requisicao.status = 400
        elif isinstance(erro, PermissaoNegadaError):
            requisicao.status = 403
        elif isinstance(erro, NaoEncontradoError):
            requisicao.status = 404
        elif not isinstance(erro, NucleoError) or isinstance(erro, BancoError):
            requisicao.status = 500
        emitir_comando("message", kind="error", text=cls._texto_do_erro(erro))

    @classmethod
    def mostrar_erro(cls, erro: Exception) -> None:
        """Para o `except` de uma página: mostra o erro e deixa a tela seguir.

        Erro de campo vai para baixo do campo. Detalhe do banco nunca aparece fora do modo debug.
        """
        if isinstance(erro, ValidacaoError) and erro.campos:
            requisicao_atual().erros = {"form": erro.form, "fields": erro.campos}
        else:
            emitir_comando("message", kind="error", text=cls._texto_do_erro(erro))

    @classmethod
    def _texto_do_erro(cls, erro: Exception) -> str:
        """Erro de negócio aparece inteiro. O inesperado vai para o log; na tela, só em modo debug."""
        if isinstance(erro, NucleoError) and not isinstance(erro, BancoError):
            return str(erro)
        codigo = requisicao_atual().request_id
        _log.error("Erro na requisição %s", codigo, exc_info=erro)
        if cls.get_debug_mode():
            return f"{type(erro).__name__}: {erro}"
        # no 500 o próprio React acrescenta o código; aqui também, porque o erro pode vir com 200
        return _t("Error") if requisicao_atual().status == 500 else f"{_t('Error')} ({codigo})"

    @staticmethod
    def filter_input() -> None:
        """Apaga texto que o banco leria como SQL: `(SELECT ...` e `NOESC:...`, em qualquer nível. Recusa o
        que não vira UTF-8 (metade de um emoji, por exemplo), que quebraria no banco."""
        requisicao = requisicao_atual()
        params, requisicao.params = requisicao.params, {}  # recusado, não chega nem ao log
        requisicao.params = _filtrar(params)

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
        """Função `(classe, metodo) -> bool`. Bloqueia a execução e desabilita os botões."""
        cls._action_verification = callback

    @classmethod
    def set_session_verification(cls, callback: Callable[[], Any] | None) -> None:
        """Função que derruba a sessão que não vale mais. O engine chama ao abrir a sessão, antes de tudo."""
        cls._session_verification = callback

    @classmethod
    def verificar_sessao(cls) -> None:
        if cls._session_verification is not None:
            cls._session_verification()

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
    def load_action(action: Any) -> None:
        """Executa uma TAction no navegador, como se a pessoa tivesse clicado."""
        emitir_comando("load_page", action=action.to_json())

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
        """Endereço base do sistema: `general.url`. Sem ela, o do pedido, que vem do cabeçalho Host e quem
        chama pode inventar: não use em e-mail."""
        configurado = AdiantiApplicationConfig.get().get("general", {}).get("url")
        return str(configurado or requisicao_atual().url).rstrip("/")


def codigo_csrf(criar: bool = False) -> str | None:
    """Código que todo POST de quem está logado traz de volta em X-CSRF-Token. Visitante não tem.

    Nasce na primeira resposta depois do login, porque `TSession.regenerate` apaga o anterior.
    """
    from nucleo.registry.tsession import TSession

    if not TSession.get_value("logged"):
        return None
    codigo = TSession.get_value("csrf_token")
    if not codigo and criar:
        codigo = secrets.token_urlsafe(32)
        TSession.set_value("csrf_token", codigo)
    return codigo


def _acao(class_name: str, method: str | None, parameters: Parametros) -> dict[str, Any]:
    """Ação no formato do contrato JSON. Guarda de onde veio em previous_class e previous_method."""
    params = {k: v for k, v in (parameters or {}).items() if k != "static"}
    origem_classe, origem_metodo = params.pop("class", None), params.pop("method", None)
    if origem_classe and origem_classe != class_name:
        params["previous_class"] = origem_classe
    if origem_metodo and origem_metodo != method:
        params["previous_method"] = origem_metodo
    return {"class": class_name, "method": method, "params": params, "static": False, "post": False}


def _exigir_utf8(texto: Any) -> None:
    try:
        str(texto).encode()
    except UnicodeEncodeError:
        raise PedidoInvalidoError(_t("Invalid request")) from None


def _filtrar(valor: Any) -> Any:
    if isinstance(valor, dict):
        for chave in valor:
            _exigir_utf8(chave)
        return {chave: _filtrar(item) for chave, item in valor.items()}
    if isinstance(valor, list):
        return [_filtrar(item) for item in valor]
    if isinstance(valor, str):
        _exigir_utf8(valor)
        valor = valor.replace("\x00", "")  # o PostgreSQL não aceita
        return "" if valor.upper().startswith(("(SELECT", "NOESC:")) else valor
    return valor
