"""Ação de linha do datagrid. Leva os campos da linha como parâmetros.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Self

from nucleo.control.taction import TAction
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError
from nucleo.util.std_class import ler_propriedade

_t = AdiantiCoreTranslator.translate


class TDataGridAction(TAction):
    def __init__(self, action: Any, parameters: Mapping[str, Any] | None = None) -> None:
        super().__init__(action, parameters)
        self._field: str | None = None
        self._fields: list[str] = []
        self._label = ""
        self._title: str | None = None
        self._image: str | None = None
        self._button_class: str | None = None
        self._use_button = False
        self._display_condition: Callable[[Any], bool] | None = None
        if parameters:
            self.set_fields(self.get_field_parameters())

    def set_field(self, field: str) -> None:
        """O valor do campo vai como `key` e com o próprio nome."""
        self._field = field
        self.set_parameter("key", f"{{{field}}}")
        self.set_parameter(field, f"{{{field}}}")

    def set_fields(self, fields: list[str]) -> None:
        self._fields = list(fields)
        if fields and not self._field and not self.get_parameter("key"):
            self.set_parameter("key", f"{{{fields[0]}}}")
        for campo in fields:
            if campo not in self._param:
                self.set_parameter(campo, f"{{{campo}}}")

    def get_field(self) -> str | None:
        return self._field

    def get_fields(self) -> list[str]:
        return self._fields

    def field_defined(self) -> bool:
        return bool(self._field or self._fields)

    def set_label(self, label: str) -> None:
        self._label = label

    def get_label(self) -> str:
        return self._label

    def set_title(self, title: str) -> None:
        """Dica do ícone. Sem ela, vale o rótulo."""
        self._title = title

    def get_title(self) -> str | None:
        return self._title

    def enable_post(self) -> None:
        """Manda junto os dados do formulário."""
        self.set_post(True)

    def set_image(self, image: str | None) -> None:
        self._image = image

    def get_image(self) -> str | None:
        return self._image

    def set_button_class(self, button_class: str) -> None:
        self._button_class = button_class

    def get_button_class(self) -> str | None:
        return self._button_class

    def set_use_button(self, use_button: bool) -> None:
        self._use_button = use_button

    def get_use_button(self) -> bool:
        return self._use_button

    def set_display_condition(self, display_condition: Callable[[Any], bool]) -> None:
        self._display_condition = display_condition

    def get_display_condition(self) -> Callable[[Any], bool] | None:
        return self._display_condition

    def to_model(self) -> dict[str, Any]:
        """Aparência da ação, igual em todas as linhas."""
        so_icone = self._image and not self._use_button
        modelo = {
            "label": self._title if so_icone and self._title else self._label,
            "icon": self._image,
            "class": self._button_class,
            "use_button": self._use_button or None,
        }
        return {chave: valor for chave, valor in modelo.items() if valor is not None}

    def prepare(self, object: Any) -> Self:
        if not self.field_defined():
            raise NucleoError(
                f"{_t('Field for action ^1 not defined', self.to_string())}. "
                f"{_t('Use the ^1 method', 'set_field()')}."
            )
        campo = self._field or self._fields[0]
        if "->" not in campo and ler_propriedade(object, campo) is None:
            raise NucleoError(_t("Field ^1 not exists or contains NULL value", campo))
        return super().prepare(object)
