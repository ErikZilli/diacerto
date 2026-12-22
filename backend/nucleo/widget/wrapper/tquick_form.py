"""Formulário em tabela, um rótulo e um campo por vez.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from nucleo.control.taction import TAction
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError
from nucleo.validator import TFieldValidator, TRequiredValidator
from nucleo.widget.container import THBox, TTable, TTableCell, TTableRow
from nucleo.widget.form.grupo_de_opcoes import GrupoDeOpcoes
from nucleo.widget.form.tbutton import TButton, botao_do_formulario, texto_do_rotulo
from nucleo.widget.form.tfield import TField
from nucleo.widget.form.tform import TForm
from nucleo.widget.form.thidden import THidden
from nucleo.widget.form.tlabel import TLabel


class TQuickForm(TForm):
    """Para tela nova, prefira o BootstrapFormBuilder, que se ajusta ao celular."""

    def __init__(self, name: str = "my_form") -> None:
        super().__init__(name)
        self._table = TTable()
        self._fields_by_row = 1
        self._field_positions = 0
        self._current_row: TTableRow | None = None
        self._title_cell: TTableCell | None = None
        self._action_cell: TTableCell | None = None
        self._actions_container: THBox | None = None
        self._action_buttons: list[TButton] = []
        self._input_rows: list[tuple[TLabel, list[TField], bool, TTableRow]] = []
        self.add(self._table)

    def _tipo(self) -> str:
        return "TForm"

    def get_table(self) -> TTable:
        return self._table

    def get_container(self) -> TTable:
        return self._table

    def get_actions_container(self) -> THBox | None:
        return self._actions_container

    def get_input_rows(self) -> list[tuple[TLabel, list[TField], bool, TTableRow]]:
        """Rótulo, campos, se é obrigatório e a linha da tabela."""
        return self._input_rows

    def set_fields_by_row(self, count: int) -> None:
        if count not in (1, 2, 3):
            mensagem = "The method (^1) just accept values of type ^2 between ^3 and ^4"
            partes = ("TQuickForm.set_fields_by_row", "integer", "1", "3")
            raise NucleoError(AdiantiCoreTranslator.translate(mensagem, *partes))
        self._fields_by_row = count
        self._ajustar_largura()

    def get_fields_by_row(self) -> int:
        return self._fields_by_row

    def _ajustar_largura(self) -> None:
        for celula in (self._title_cell, self._action_cell):
            if celula is not None:
                celula.set_property("colspan", 2 * self._fields_by_row)

    def set_form_title(self, title: str) -> None:
        linha = self.add_row()
        linha.set_property("class", "tformtitle")
        self._table.set_property("width", "100%")
        self._title_cell = linha.add_cell(TLabel(title))
        self._ajustar_largura()

    def add_row(self) -> TTableRow:
        """Linha livre na tabela."""
        return self._table.add_row()

    def _linha(self) -> TTableRow:
        if self._current_row is None or self._field_positions % self._fields_by_row == 0:
            self._current_row = self.add_row()
            self._current_row.set_property("class", "tformrow")
        self._field_positions += 1
        return self._current_row

    def _rotulo(self, label: Any, campo: TField | None, obrigatorio: bool) -> TLabel:
        rotulo = label if isinstance(label, TLabel) else TLabel(texto_do_rotulo(label))
        if obrigatorio:
            rotulo.set_font_color("#FF0000")
        if campo is not None and not rotulo.get_property("for"):
            rotulo.set_property("for", f"{self._name}_{campo.get_name()}")
        return rotulo

    def add_quick_field(
        self,
        label: Any,
        object: TField,
        size: Any = 200,
        validator: TFieldValidator | None = None,
        label_size: Any = None,
    ) -> TTableRow:
        """Rótulo e campo na tabela. Campo escondido entra sem linha."""
        if size and not isinstance(object, THidden | GrupoDeOpcoes):
            object.set_size(size)
        self.add_field(object)
        obrigatorio = isinstance(validator, TRequiredValidator)
        rotulo = self._rotulo(label, object, obrigatorio)
        object.set_label(rotulo.get_value())
        if validator is not None:
            object.add_validation(rotulo.get_value(), validator)
        if isinstance(object, THidden):
            self.add(object)
            return TTableRow("tbody")
        if label_size:
            rotulo.set_size(label_size)
        linha = self._linha()
        linha.add_cell(rotulo).set_property("width", "30%")
        linha.add_cell(object)
        self._input_rows.append((rotulo, [object], obrigatorio, linha))
        return linha

    def add_quick_fields(self, label: Any, objects: Iterable[TField], required: bool = False) -> TTableRow:
        """Vários campos lado a lado, com um rótulo só."""
        campos = list(objects)
        rotulo = self._rotulo(label, campos[0] if campos else None, required)
        for campo in campos:
            self.add_field(campo)
            if not isinstance(campo, TButton):
                campo.set_label(rotulo.get_value())
        linha = self._linha()
        linha.add_cell(rotulo)
        linha.add_cell(THBox.pack(*campos))
        self._input_rows.append((rotulo, campos, required, linha))
        return linha

    def add_quick_action(self, label: Any, action: TAction, icon: str | None = "fa:save") -> TButton:
        """Botão que manda o formulário."""
        return self._botao(botao_do_formulario(self._name, label, action, icon))

    def add_quick_button(self, label: Any, action: str, icon: str | None = "fa:save") -> TButton:
        """`action` é o nome de uma função registrada no React."""
        return self._botao(botao_do_formulario(self._name, label, action, icon))

    def _botao(self, botao: TButton) -> TButton:
        if self._actions_container is None:
            self._actions_container = THBox()
            linha = self.add_row()
            linha.set_property("class", "tformaction")
            self._action_cell = linha.add_cell(self._actions_container)
            self._ajustar_largura()
        self._actions_container.add(botao)
        self._action_buttons.append(botao)
        return botao

    def del_actions(self) -> None:
        self._action_buttons = []
        if self._actions_container is not None:
            self._actions_container.clear_children()

    def get_action_buttons(self) -> list[TButton]:
        return self._action_buttons

    def detach_action_buttons(self) -> list[TButton]:
        """Tira os botões do formulário e devolve, para pôr no rodapé de um painel."""
        botoes = self._action_buttons
        self.del_actions()
        return botoes
