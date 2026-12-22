"""Formulário: junta os campos, lê o que foi enviado, valida e preenche. Mínimo da F2.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.contexto import emitir_comando
from nucleo.core.excecoes import NucleoError, ValidacaoError
from nucleo.util.std_class import StdClass, ler_propriedade
from nucleo.widget.base.telement import TElement
from nucleo.widget.form.tbutton import TButton
from nucleo.widget.form.tfield import TField


class TForm(TElement):
    def __init__(self, name: str = "my_form") -> None:
        super().__init__("form")
        self._name = name
        self._fields: dict[str, TField] = {}
        self._silent_fields: set[str] = set()

    def set_name(self, name: str) -> None:
        self._name = name

    def get_name(self) -> str:
        return self._name

    def add_field(self, field: TField) -> None:
        nome = field.get_name()
        if nome in self._fields and self._fields[nome] is not field:
            mensagem = 'You have already added a field called "^1" inside the form'
            raise NucleoError(AdiantiCoreTranslator.translate(mensagem, nome))
        self._fields[nome] = field
        field.set_form_name(self._name)

    def del_field(self, field: TField) -> None:
        self._fields = {nome: campo for nome, campo in self._fields.items() if campo is not field}

    def set_fields(self, fields: Iterable[TField]) -> None:
        self._fields = {}
        for campo in fields:
            self.add_field(campo)

    def get_field(self, name: str) -> TField | None:
        return self._fields.get(name)

    def get_fields(self) -> dict[str, TField]:
        return self._fields

    def silent_field(self, name: str) -> None:
        """Campo que não entra no get_data."""
        self._silent_fields.add(name)

    def set_editable(self, bool: bool) -> None:
        for campo in self._campos():
            campo.set_editable(bool)

    def _campos(self) -> list[TField]:
        return [campo for campo in self._fields.values() if not isinstance(campo, TButton)]

    def clear(self, keep_defaults: bool = False) -> None:
        if not keep_defaults:
            for campo in self._campos():
                campo.set_value(None)

    def set_data(self, object: Any) -> None:
        """Preenche os campos com o que não for nulo no objeto."""
        for campo in self._campos():
            valor = ler_propriedade(object, campo.get_name())
            if valor is not None:
                campo.set_value(valor)

    def get_data(self, class_name: Any = StdClass) -> Any:
        """Objeto com o que foi enviado. Só entram os campos deste formulário, nunca um parâmetro a mais."""
        if isinstance(class_name, str):
            from nucleo.core.adianti_core_loader import AdiantiCoreLoader

            nome, class_name = class_name, AdiantiCoreLoader.autoload(class_name)
            if class_name is None:
                raise NucleoError(AdiantiCoreTranslator.translate("Class ^1 not found", nome))
        objeto = class_name()
        for campo in self._campos():
            if campo.get_name() not in self._silent_fields:
                setattr(objeto, campo.get_name(), campo.get_post_data())
        return objeto

    def validate(self) -> None:
        """Valida todos os campos e junta os erros em um ValidacaoError só."""
        self.set_data(self.get_data())
        erros: dict[str, list[str]] = {}
        for campo in self._campos():
            try:
                campo.validate()
            except ValidacaoError as erro:
                erros[campo.get_name()] = [str(erro)]
        if erros:
            raise ValidacaoError("\n".join(m for lista in erros.values() for m in lista), self._name, erros)

    @staticmethod
    def send_data(form_name: str, object: Any) -> None:
        """Preenche um formulário que já está na tela."""
        dados = dict(object if isinstance(object, Mapping) else iter(object))
        emitir_comando("send_data", form=form_name, data=dados)

    def _props(self) -> dict[str, Any]:
        return {"name": self._name}
