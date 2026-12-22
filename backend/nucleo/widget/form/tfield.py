"""Base dos campos: nome, valor, validação e leitura do que foi enviado. Mínimo da F2.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.core.contexto import emitir_comando, requisicao_atual
from nucleo.validator.tfield_validator import TFieldValidator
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
        self._size: Any = None
        self._tip: str | None = None
        self._validations: list[tuple[str, TFieldValidator, Any]] = []

    def set_name(self, name: str) -> None:
        self._name = name

    def get_name(self) -> str:
        return self._name

    def set_label(self, label: str) -> None:
        self._label = label

    def get_label(self) -> str | None:
        return self._label

    def set_value(self, value: Any) -> None:
        self._value = value

    def get_value(self) -> Any:
        return self._value

    def set_form_name(self, name: str) -> None:
        self._form_name = name

    def get_form_name(self) -> str:
        return self._form_name

    def set_tip(self, tip: str) -> None:
        self._tip = tip

    def set_editable(self, editable: bool) -> None:
        self._editable = editable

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
        self._validations.append((label, validator, parameters))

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
