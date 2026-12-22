"""O que vários campos têm em comum: ação ao mudar, ação ao sair e lista de itens."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from nucleo.control.taction import TAction
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.contexto import emitir_comando
from nucleo.util.std_class import to_text
from nucleo.widget.form.acao_do_campo import acao_json, exigir_estatica, nome_de_funcao
from nucleo.widget.form.tfield import TField


def itens_json(items: Mapping[Any, Any]) -> list[list[str]]:
    """Pares, para o JSON manter a ordem."""
    return [[to_text(chave), to_text(rotulo)] for chave, rotulo in items.items()]


def recarregar(form_name: str, name: str, items: Mapping[Any, Any], default_option: Any = None) -> None:
    extra = {} if default_option is None else {"default_option": default_option}
    emitir_comando("reload_combo", form=form_name, field=name, items=itens_json(items), **extra)


def lista_de_textos(valor: Any) -> list[str]:
    if valor in (None, "") or isinstance(valor, Mapping):
        return []
    varios = valor if isinstance(valor, list | tuple | set) else [valor]
    return [to_text(item) for item in varios]


class CampoComTroca(TField):
    """Campo que avisa quando o valor muda."""

    _change_action: TAction | None = None
    _change_function: str | None = None

    def set_change_action(self, action: TAction) -> None:
        self._change_action = exigir_estatica(action, f"{type(self).__name__}.set_change_action")

    def set_change_function(self, function: str) -> None:
        """Nome de uma função registrada no React."""
        self._change_function = nome_de_funcao(function)

    def _props(self) -> dict[str, Any]:
        return {
            **super()._props(),
            "change_action": acao_json(self._change_action),
            "change_function": self._change_function,
        }


class CampoComSaida(TField):
    """Campo que avisa quando a pessoa sai dele."""

    _exit_action: TAction | None = None
    _exit_function: str | None = None

    def set_exit_action(self, action: TAction) -> None:
        self._exit_action = exigir_estatica(action, f"{type(self).__name__}.set_exit_action")

    def set_exit_function(self, function: str) -> None:
        self._exit_function = nome_de_funcao(function)

    def _props(self) -> dict[str, Any]:
        return {
            **super()._props(),
            "exit_action": acao_json(self._exit_action),
            "exit_function": self._exit_function,
        }


class CampoComItens(CampoComTroca):
    """Campo de escolha com itens `{chave: rótulo}`."""

    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._items: dict[Any, Any] = {}

    def add_items(self, items: Mapping[Any, Any]) -> None:
        self._items = dict(items or {})

    def get_items(self) -> dict[Any, Any]:
        return self._items

    def reverse(self) -> None:
        self._items = dict(reversed(self._items.items()))

    def _props(self) -> dict[str, Any]:
        return {**super()._props(), "items": itens_json(self._items)}


class CampoDeLista(CampoComItens):
    """Campo que guarda vários valores."""

    _separator: str | None = None

    def set_value_separator(self, sep: str) -> None:
        """Guarda os valores em um texto só, separados por `sep`, em vez de uma lista."""
        self._separator = sep

    def set_value(self, value: Any) -> None:
        if self._separator and isinstance(value, str):
            value = value.split(self._separator) if value else None
        super().set_value(value)

    def get_post_data(self) -> Any:
        valores = lista_de_textos(super().get_post_data())
        return self._separator.join(valores) if self._separator else valores

    def _props(self) -> dict[str, Any]:
        return {**super()._props(), "value": lista_de_textos(self._value)}


class CampoBooleano(CampoComItens):
    """Modo Sim ou Não: na tela vale `1` ou `2`, no objeto vale True ou False."""

    _is_boolean = False

    def set_boolean_mode(self) -> None:
        self._is_boolean = True
        traduzir = AdiantiCoreTranslator.translate
        self.add_items({"1": traduzir("Yes"), "2": traduzir("No")})
        self.set_value(self._value)

    def set_value(self, value: Any) -> None:
        if self._is_boolean and value not in (None, ""):
            value = "2" if to_text(value) in ("", "0") else "1"
        super().set_value(value)

    def get_value(self) -> Any:
        return self._value == "1" if self._is_boolean else super().get_value()

    def get_post_data(self) -> Any:
        valor = super().get_post_data()
        return valor == "1" if self._is_boolean and valor != "" else valor

    def _props(self) -> dict[str, Any]:
        return {**super()._props(), "value": to_text(self._value)}
