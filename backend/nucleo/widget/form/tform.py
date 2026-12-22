"""Formulário: junta os campos, lê o que foi enviado, valida e preenche.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.contexto import emitir_comando, estado_requisicao
from nucleo.core.excecoes import NucleoError, ValidacaoError
from nucleo.util.std_class import StdClass, ler_propriedade, to_text
from nucleo.widget.base.telement import TElement
from nucleo.widget.form.tbutton import TButton
from nucleo.widget.form.tfield import TField

_formularios = estado_requisicao("nucleo_formularios")


class TForm(TElement):
    def __init__(self, name: str = "my_form") -> None:
        super().__init__("form")
        self.set_name(name)
        self._virtual_properties: dict[str, Any] = {}
        self._fields: dict[str, TField] = {}
        self._silent_fields: set[str] = set()

    def set_name(self, name: str) -> None:
        self._name = name
        _formularios.set({**(_formularios.get() or {}), name: self})

    def get_name(self) -> str:
        return self._name

    def get_id(self) -> Any:
        return self.get_property("id")

    @staticmethod
    def get_form_by_name(name: str) -> TForm | None:
        """Formulário já criado nesta requisição."""
        return (_formularios.get() or {}).get(name)

    def add(self, *children: Any, is_field: bool = False) -> None:
        """Com `is_field`, o componente também entra na lista de campos."""
        super().add(*children)
        if is_field:
            for campo in children:
                self.add_field(campo)

    def pack(self, *children: Any) -> None:
        """Troca todo o conteúdo."""
        self._children = list(children)

    def get_child(self) -> Any:
        return self._children[0] if self._children else None

    def set_virtual_property(self, name: str, value: Any) -> None:
        """Dado do programa guardado no formulário. Não vai para a tela."""
        self._virtual_properties[name] = value

    def get_virtual_property(self, name: str) -> Any:
        return self._virtual_properties.get(name)

    def add_field(self, field: TField) -> None:
        nome = field.get_name()
        if nome in self._fields and self._fields[nome] is not field:
            mensagem = 'You have already added a field called "^1" inside the form'
            raise NucleoError(AdiantiCoreTranslator.translate(mensagem, nome))
        self._fields[nome] = field
        field.set_form_name(self._name)

    def del_field(self, field: TField) -> None:
        self._fields = {nome: campo for nome, campo in self._fields.items() if campo is not field}

    def del_fields(self) -> None:
        self._fields = {}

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
        objeto = _criar(class_name)
        for campo in self._campos():
            if campo.get_name() not in self._silent_fields:
                setattr(objeto, campo.get_name(), campo.get_post_data())
        return objeto

    def get_values(self, class_name: Any = StdClass, with_options: bool = False) -> Any:
        """O que está nos campos, sem olhar o que foi enviado.

        Com `with_options`, campo de escolha devolve os textos no lugar das chaves.
        """
        objeto = _criar(class_name)
        for campo in self._campos():
            valor = campo.get_value()
            if with_options and hasattr(campo, "get_items"):
                itens = {to_text(chave): texto for chave, texto in campo.get_items().items()}
                if isinstance(valor, list | tuple):
                    valor = [itens[to_text(chave)] for chave in valor if to_text(chave) in itens]
                else:
                    valor = itens.get(to_text(valor))
            setattr(objeto, campo.get_name(), valor)
        return objeto

    def validate(self) -> None:
        """Valida todos os campos e junta os erros em um ValidacaoError só."""
        self.set_data(self.get_data())
        erros: dict[str, list[str]] = {}
        for campo in self._campos():
            try:
                campo.validate()
            except ValidacaoError as erro:
                erros.update(erro.campos or {campo.get_name(): [str(erro)]})
        if erros:
            raise ValidacaoError("\n".join(m for lista in erros.values() for m in lista), self._name, erros)

    @staticmethod
    def send_data(form_name: str, object: Any) -> None:
        """Preenche um formulário que já está na tela."""
        dados = dict(object if isinstance(object, Mapping) else iter(object))
        emitir_comando("send_data", form=form_name, data=dados)

    @staticmethod
    def enable_field(form_name: str, field: str) -> None:
        TField.enable_field(form_name, field)

    @staticmethod
    def disable_field(form_name: str, field: str) -> None:
        TField.disable_field(form_name, field)

    @staticmethod
    def show_field(form_name: str, field: str) -> None:
        """Mostra a linha do campo."""
        TField.show_field(form_name, field)

    @staticmethod
    def hide_field(form_name: str, field: str) -> None:
        TField.hide_field(form_name, field)

    def _props(self) -> dict[str, Any]:
        return {"name": self._name}


def _criar(classe: Any) -> Any:
    if isinstance(classe, str):
        from nucleo.core.adianti_core_loader import AdiantiCoreLoader

        nome, classe = classe, AdiantiCoreLoader.autoload(classe)
        if classe is None:
            raise NucleoError(AdiantiCoreTranslator.translate("Class ^1 not found", nome))
    return classe()
