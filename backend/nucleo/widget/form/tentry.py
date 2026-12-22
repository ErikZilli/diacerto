"""Campo de texto, com máscara de texto ou de número.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from decimal import Decimal
from typing import Any

from nucleo.core.contexto import emitir_comando
from nucleo.util.std_class import to_text
from nucleo.widget.form.campos_com_acao import CampoComSaida


class TEntry(CampoComSaida):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._mask: str | None = None
        self._numeric_mask: dict[str, Any] | None = None
        self._replace_on_post = False
        self._force_case: str | None = None
        self._inner_icon: dict[str, Any] | None = None
        self._completion: list[str] | None = None
        self._completion_service: dict[str, Any] | None = None
        self._delimiter: str | None = None
        self._autocomplete = True
        self._exit_on_enter = False
        self._toggle_visibility = False

    def set_input_type(self, type: str) -> None:
        self._input_type = type

    def set_max_length(self, length: int) -> None:
        self._max_length = length if length > 0 else None

    def set_min_length(self, length: int) -> None:
        """Letras digitadas antes de aparecerem as sugestões."""
        self._min_length = length

    def force_lower_case(self) -> None:
        self._force_case = "lower"

    def force_upper_case(self) -> None:
        self._force_case = "upper"

    def set_inner_icon(self, image: Any, side: str = "right") -> None:
        """`image` é o texto do ícone (`fa:user`) ou um TImage."""
        self._inner_icon = {"icon": texto_do_icone(image), "side": side}

    def enable_toggle_visibility(self, toggle_visibility: bool = True) -> None:
        """Esconde o que foi digitado, com um botão para mostrar."""
        self._toggle_visibility = toggle_visibility

    def exit_on_enter(self) -> None:
        self._exit_on_enter = True

    def disable_auto_complete(self) -> None:
        self._autocomplete = False

    def set_completion(self, options: Iterable[Any]) -> None:
        """Sugestões que aparecem ao digitar."""
        self._completion = [to_text(opcao) for opcao in options]

    def set_delimiter(self, delimiter: str) -> None:
        """Aceita várias sugestões no mesmo campo, separadas por `delimiter`."""
        self._delimiter = delimiter

    def set_mask(self, mask: str, replace_on_post: bool = False) -> None:
        """Com `replace_on_post`, só letras e números chegam ao banco."""
        self._mask, self._replace_on_post = mask, replace_on_post

    def set_numeric_mask(
        self,
        decimals: int,
        decimals_separator: str,
        thousand_separator: str,
        replace_on_post: bool = False,
        reverse: bool = False,
        allow_negative: bool = True,
    ) -> None:
        self._numeric_mask = {
            "decimals": decimals if decimals_separator else 0,
            "decimal_separator": decimals_separator if decimals else "",
            "thousand_separator": thousand_separator,
            "allow_negative": allow_negative,
        }
        self._replace_on_post = replace_on_post

    def get_post_data(self) -> Any:
        valor = super().get_post_data()
        if not self._replace_on_post or not isinstance(valor, str):
            return valor
        if self._numeric_mask:
            decimal = self._numeric_mask["decimal_separator"]
            sem_milhar = valor.replace(self._numeric_mask["thousand_separator"], "")
            return sem_milhar.replace(decimal, ".") if decimal else sem_milhar
        return re.sub(r"[^A-Za-z0-9]+", "", valor) if self._mask else valor

    @staticmethod
    def reload_completion(form_name: str, field: str, list: Iterable[Any]) -> None:
        """Troca as sugestões de um campo que já está na tela."""
        emitir_comando("reload_completion", form=form_name, field=field, items=[to_text(i) for i in list])

    @staticmethod
    def change_mask(form_name: str, name: str, mask: str) -> None:
        emitir_comando("change_mask", form=form_name, field=name, mask=mask)

    def _valor_na_mascara(self) -> Any:
        """Com `replace_on_post` o banco guarda sem a máscara, então ela volta aqui."""
        if self._mask and self._replace_on_post and self._value not in (None, ""):
            return formatar_mascara(self._mask, to_text(self._value))
        return format(self._value, "f") if isinstance(self._value, Decimal) else self._value

    def _props(self) -> dict[str, Any]:
        return {
            **super()._props(),
            "value": self._valor_na_mascara(),
            "mask": self._mask,
            "numeric_mask": self._numeric_mask,
            "max_length": self._max_length,
            "min_length": self._min_length,
            "input_type": self._input_type,
            "force_case": self._force_case,
            "inner_icon": self._inner_icon,
            "completion": self._completion,
            "completion_service": self._completion_service,
            "delimiter": self._delimiter,
            "autocomplete": None if self._autocomplete else False,
            "exit_on_enter": self._exit_on_enter or None,
            "toggle_visibility": self._toggle_visibility or None,
        }


def texto_do_icone(valor: Any) -> str | None:
    """Aceita o texto do ícone ou um TImage."""
    ler = getattr(valor, "get_icon", None)
    return ler() if ler else valor or None


def formatar_mascara(mascara: str, valor: str) -> str:
    """`formatar_mascara("999.999", "123456")` devolve `123.456`. Para no fim do valor."""
    letras = iter(re.sub(r"[^A-Za-z0-9]+", "", valor))
    saida, fixos = "", ""
    for simbolo in mascara:
        if simbolo in "-_./\\:|()[]{} ,":
            fixos += simbolo
            continue
        letra = next(letras, None)
        if letra is None:
            return saida
        saida, fixos = saida + fixos + letra, ""
    return saida + fixos + "".join(letras)
