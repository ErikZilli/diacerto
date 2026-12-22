"""Monta formulários em linhas e abas. Mínimo da F2.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from nucleo.control.taction import TAction
from nucleo.widget.base.telement import desenhar
from nucleo.widget.form.tbutton import TButton
from nucleo.widget.form.tfield import TField
from nucleo.widget.form.tform import TForm


class LinhaDoFormulario:
    """Devolvida por add_fields. `layout` é a lista de classes: `["col-sm-6", "col-sm-6"]`."""

    def __init__(self, tipo: str, slots: list[list[Any]]) -> None:
        self.tipo, self.slots = tipo, slots
        self.layout: list[str] | None = None

    def show(self) -> dict[str, Any]:
        return {"kind": self.tipo, "layout": self.layout, "slots": [desenhar(slot) for slot in self.slots]}


class BootstrapFormBuilder(TForm):
    def __init__(self, name: str = "my_form") -> None:
        super().__init__(name)
        self._title: str | None = None
        self._pages: list[tuple[str | None, list[LinhaDoFormulario]]] = []
        self._current_page = 0
        self._field_sizes: Any = None
        self._actions: list[TButton] = []
        self._header_actions: list[Any] = []

    def set_form_title(self, title: str) -> None:
        self._title = title

    def get_form_title(self) -> str | None:
        return self._title

    def set_field_sizes(self, size: Any) -> None:
        self._field_sizes = size

    def set_current_page(self, i: int) -> None:
        self._current_page = i

    def append_page(self, title: str | None) -> None:
        self._pages.append((title, []))

    def add_fields(self, *slots: Iterable[Any]) -> LinhaDoFormulario:
        """Cada argumento é uma lista de componentes: `add_fields([TLabel("Nome")], [nome])`."""
        linha = self._linha("fields", slots)
        for slot in linha.slots:
            for campo in slot:
                if isinstance(campo, TField):
                    self.add_field(campo)
        return linha

    def add_content(self, *slots: Iterable[Any]) -> LinhaDoFormulario:
        return self._linha("content", slots)

    def _linha(self, tipo: str, slots: Iterable[Iterable[Any]]) -> LinhaDoFormulario:
        if not self._pages:
            self.append_page(None)
        linha = LinhaDoFormulario(tipo, [list(slot) for slot in slots])
        self._pages[-1][1].append(linha)
        return linha

    def add_action(
        self, label: str, action: TAction, icon: str | None = "fa:save", name: str | None = None
    ) -> TButton:
        """Botão que manda os dados do formulário."""
        return self._botao(label, action, icon, name, post=True)

    def add_action_link(self, label: str, action: TAction, icon: str | None = "fa:save") -> TButton:
        """Botão que só navega."""
        return self._botao(label, action, icon, None, post=False)

    def _botao(self, label: str, action: TAction, icon: str | None, name: str | None, post: bool) -> TButton:
        botao = TButton(name or f"btn_{action.get_action()[1]}_{len(self._actions)}")
        botao.set_action(action, label, post)
        botao.set_image(icon)
        self._actions.append(botao)
        return botao

    def add_header_widget(self, widget: Any) -> None:
        self._header_actions.append(widget)

    def get_action_buttons(self) -> list[TButton]:
        return self._actions

    def del_actions(self) -> None:
        self._actions = []

    def _props(self) -> dict[str, Any]:
        return {
            "name": self._name,
            "title": self._title,
            "current_page": self._current_page or None,
            "field_sizes": self._field_sizes,
            "header_actions": desenhar(self._header_actions) or None,
            "pages": [{"title": t, "rows": [linha.show() for linha in linhas]} for t, linhas in self._pages],
            "actions": desenhar(self._actions),
        }
