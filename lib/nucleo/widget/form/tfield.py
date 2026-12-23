"""Base dos campos: nome, valor, validação e leitura do que foi enviado.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from nucleo.core.contexto import emitir_comando, requisicao_atual
from nucleo.validator.temail_validator import TEmailValidator
from nucleo.validator.tfield_validator import TFieldValidator
from nucleo.validator.tmax_length_validator import TMaxLengthValidator
from nucleo.validator.tmin_length_validator import TMinLengthValidator
from nucleo.validator.trequired_validator import TRequiredValidator
from nucleo.widget.base.telement import TElement


class TField(TElement):
    def __init__(self, name: str) -> None:
        super().__init__("input")
        self._name = name
        self._value: Any = None
        self._label: str | None = None
        self._form_name = ""
        self._editable = True
        self._post_when_locked = False
        self._size: Any = None
        self._tip: str | None = None
        self._validations: list[tuple[str, TFieldValidator, Any]] = []
        self._value_callback: Callable[[Any, Any], Any] | None = None
        self._input_type: str | None = None
        self._min_length: int | None = None
        self._max_length: int | None = None

    def set_name(self, name: str) -> None:
        self._name = name

    def get_name(self) -> str:
        return self._name

    def set_label(self, label: str) -> None:
        self._label = label

    def get_label(self) -> str | None:
        return self._label

    def set_id(self, id: str) -> None:
        self.set_property("id", id)

    def get_id(self) -> Any:
        return self.get_property("id")

    def set_value(self, value: Any) -> None:
        self._value = value
        if self._value_callback is not None:
            self._value_callback(self, value)

    def set_value_callback(self, callback: Callable[[Any, Any], Any]) -> None:
        """`callback(campo, valor)` roda depois de cada `set_value`."""
        self._value_callback = callback

    def get_value(self) -> Any:
        return self._value

    def set_form_name(self, name: str) -> None:
        self._form_name = name

    def get_form_name(self) -> str:
        return self._form_name

    def set_tip(self, tip: str) -> None:
        self._tip = tip

    def set_editable(self, editable: bool) -> None:
        """Campo travado: o que vier do navegador é ignorado pelo `get_data`, e o banco mantém o valor.

        A chave do registro é a exceção. Ver `enable_post_when_locked`.
        """
        self._editable = editable

    def enable_post_when_locked(self) -> None:
        """Lê o que o navegador mandar mesmo com o campo travado.

        Para campo que outra ação preenche na tela (`send_data`). A pessoa pode trocar o valor: confira.
        """
        self._post_when_locked = True

    def accepts_post(self) -> bool:
        return self._editable or self._post_when_locked

    def get_editable(self) -> bool:
        return self._editable

    def set_size(self, width: Any, height: Any = None) -> None:
        self._size = width

    def get_size(self) -> Any:
        return self._size

    def get_post_data(self) -> Any:
        """O que o navegador mandou, já no formato do banco. Campo que não veio vale texto vazio."""
        return requisicao_atual().params.get(self._name, "")

    def add_validation(self, label: str, validator: TFieldValidator, parameters: Any = None) -> None:
        """Além de validar no servidor, passa para o campo o tipo e o tamanho que o validador pede."""
        self._validations.append((label, validator, parameters))
        if isinstance(validator, TEmailValidator):
            self._input_type = "email"
        elif isinstance(validator, TMinLengthValidator):
            self._min_length = parameters[0]
        elif isinstance(validator, TMaxLengthValidator):
            self._max_length = parameters[0]

    def get_validations(self) -> list[tuple[str, TFieldValidator, Any]]:
        return self._validations

    def is_required(self) -> bool:
        return any(isinstance(validador, TRequiredValidator) for _, validador, _ in self._validations)

    def validate(self) -> None:
        """Lança ValidacaoError no primeiro validador que recusar o valor."""
        for rotulo, validador, parametros in self._validations:
            validador.validate(rotulo, self.get_value(), parametros)

    @staticmethod
    def enable_field(form_name: str, field: str) -> None:
        emitir_comando("field_state", form=form_name, field=field, state="enable")

    @staticmethod
    def disable_field(form_name: str, field: str) -> None:
        emitir_comando("field_state", form=form_name, field=field, state="disable")

    @staticmethod
    def clear_field(form_name: str, field: str) -> None:
        emitir_comando("field_state", form=form_name, field=field, state="clear")

    @staticmethod
    def show_field(form_name: str, field: str) -> None:
        emitir_comando("field_state", form=form_name, field=field, state="show")

    @staticmethod
    def hide_field(form_name: str, field: str) -> None:
        emitir_comando("field_state", form=form_name, field=field, state="hide")

    def _props(self) -> dict[str, Any]:
        return {
            "name": self._name,
            "value": self._value,
            "label": self._label,
            "editable": None if self._editable else False,
            "required": True if self.is_required() else None,
            "size": self._size,
            "tip": self._tip,
            "placeholder": self.get_property("placeholder"),
        }
