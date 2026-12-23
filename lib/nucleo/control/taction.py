"""Ação: classe, método e parâmetros que o navegador devolve ao servidor.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import copy
import inspect
from collections.abc import Iterable, Mapping
from typing import Any, Self

from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.adianti_core_loader import AdiantiCoreLoader
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.contexto import requisicao_atual
from nucleo.core.excecoes import NucleoError
from nucleo.core.permissao import metodo_publico
from nucleo.util.adianti_template_handler import AdiantiTemplateHandler
from nucleo.util.std_class import is_scalar, ler_propriedade

_t = AdiantiCoreTranslator.translate
_RESERVADOS = ("class", "method", "static")


class TAction:
    def __init__(self, action: Any, parameters: Mapping[str, Any] | None = None) -> None:
        """`action` é `[self, "on_save"]`, `[Classe, "on_save"]` ou `["Classe", "on_save"]`."""
        self._classe: type | None = None
        self._param: dict[str, Any] = {}
        self._properties: dict[str, Any] = {}
        self._use_popover = False
        self._post: bool | None = None
        if not isinstance(action, list | tuple) or len(action) != 2 or not isinstance(action[1], str):
            raise NucleoError(_t("Method ^1 must receive a parameter of type ^2", "TAction", "Callback"))
        alvo, metodo = action
        if isinstance(alvo, str):
            nome = alvo
            self._classe = AdiantiCoreLoader.autoload(alvo)
        else:
            self._classe = alvo if isinstance(alvo, type) else type(alvo)
            nome = self._classe.__name__
        self._action = (nome, metodo)
        if not self.validate():
            raise NucleoError(
                f"{_t('Method ^1 must receive a parameter of type ^2', 'TAction', 'Callback')}. "
                f"{_t('Check if the action (^1) exists', self.to_string())}"
            )
        for chave, valor in (parameters or {}).items():
            if chave not in ("class", "method"):
                self.set_parameter(chave, valor)

    def validate(self) -> bool:
        """A classe existe e o método pode ser chamado pelo navegador."""
        return self._classe is not None and metodo_publico(self._classe, self._action[1])

    def set_post(self, post: bool = True) -> None:
        """Manda os dados do formulário e não vira endereço. Obrigatório em ação comum que grava."""
        self._post = post

    def disable_state(self) -> None:
        """Não grava a ação no histórico do navegador."""
        self.set_parameter("register_state", "false")

    def clone_with_parameters(self, parameters: Mapping[str, Any] | None = None) -> Self:
        clone = copy.copy(self)
        clone._param = {**self._param, **(parameters or {})}
        return clone

    def get_field_parameters(self) -> list[str]:
        """Nomes dos campos usados como `{campo}` nos parâmetros."""
        textos = [v for v in self._param.values() if isinstance(v, str)]
        return [v[1:-1] for v in textos if v.startswith("{") and v.endswith("}")]

    def to_string(self) -> str:
        return "::".join(self._action)

    def set_parameter(self, param: str, value: Any) -> None:
        self._param[param] = value

    def set_parameters(self, parameters: Mapping[str, Any] | None) -> None:
        """Troca todos os parâmetros. Serve para repassar os da requisição: classe e método não entram."""
        self._param = {k: v for k, v in (parameters or {}).items() if k not in _RESERVADOS}

    def get_parameter(self, param: str) -> Any:
        return self._param.get(param)

    def get_parameters(self) -> dict[str, Any]:
        return self._param

    def get_action(self) -> tuple[str, str]:
        return self._action

    def get_page_class(self) -> type | None:
        return self._classe

    def set_property(self, property: str, value: Any) -> None:
        self._properties[property] = value

    def get_property(self, property: str) -> Any:
        return self._properties.get(property)

    def prepare(self, object: Any) -> Self:
        """Cópia com `{campo}` trocado pelo valor do objeto. O parâmetro `*` leva todos os campos."""
        parametros = dict(self._param)
        if parametros.pop("*", None):
            itens = object.items() if isinstance(object, Mapping) else iter(object)
            parametros.update({k: v for k, v in itens if is_scalar(v)})
            literais = set(parametros) - set(self._param)  # dado do registro não é modelo
        else:
            literais = set()
        acao = copy.copy(self)
        acao._param = {k: v if k in literais else _trocar(v, object) for k, v in parametros.items()}
        return acao

    def preserve_request_parameters(self, request_parameters: Iterable[str] = ()) -> None:
        recebidos = requisicao_atual().params
        for nome in request_parameters:
            if recebidos.get(nome) is not None:
                self.set_parameter(nome, recebidos[nome])

    def is_static(self) -> bool:
        if str(self._param.get("static") or "") == "1" or self._param.get("static") is True:
            return True
        definicao = inspect.getattr_static(self._classe, self._action[1], None)
        return isinstance(definicao, staticmethod | classmethod)

    def use_popover(self) -> None:
        self._use_popover = True

    def is_popover(self) -> bool:
        return self._use_popover

    def is_allowed(self) -> bool:
        return AdiantiCoreApplication.pode_executar(*self._action)

    def serialize(self, format_action: bool = True, check_permission: bool = False) -> str:
        """Endereço da ação. Com `format_action=False`, só a parte depois do `?`."""
        if check_permission and not self.is_allowed():
            return "#disabled"
        parametros = {**self._param, **({"static": "1"} if self.is_static() else {})}
        estatico = parametros.pop("static", None)
        endereco = AdiantiCoreApplication.build_http_query(*self._action, parametros)
        if estatico:
            endereco += "&static=1"
        return endereco if format_action else endereco.partition("?")[2]

    def to_json(self, post: bool = False, check_permission: bool = True) -> dict[str, Any]:
        """Ação no formato do contrato. `post` é o padrão do componente; `set_post` manda mais."""
        if check_permission and not self.is_allowed():
            return {"disabled": True}
        parametros = {k: v for k, v in self._param.items() if k not in _RESERVADOS}
        registrar = str(parametros.pop("register_state", "")).lower() != "false"
        classe, metodo = self._action
        acao = {
            "class": classe,
            "method": metodo,
            "params": parametros,
            "static": self.is_static(),
            "post": post if self._post is None else self._post,
        }
        return acao if registrar else {**acao, "register_state": False}


def _trocar(valor: Any, objeto: Any) -> Any:
    if not isinstance(valor, str) or "{" not in valor:
        return valor
    campo = valor[1:-1]
    if valor == f"{{{campo}}}" and campo.isidentifier():
        return ler_propriedade(objeto, campo)  # campo sozinho mantém o tipo (número continua número)
    return AdiantiTemplateHandler.replace(valor, objeto)
