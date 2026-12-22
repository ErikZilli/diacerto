"""Formulário em cartão centralizado, como o de entrar no sistema.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.control.taction import TAction
from nucleo.widget.base.telement import desenhar
from nucleo.widget.form.tbutton import TButton, botao_do_formulario, texto_do_rotulo
from nucleo.widget.form.tfield import TField
from nucleo.widget.form.tform import TForm


class TModalForm(TForm):
    def __init__(self, name: str = "my_form") -> None:
        super().__init__(name)
        self._title: str | None = None
        self._rows: list[dict[str, Any]] = []
        self._actions: list[TButton] = []
        self._footer_actions: list[Any] = []

    def set_form_title(self, title: str) -> None:
        self._title = title

    def get_form_title(self) -> str | None:
        return self._title

    def add_row_field(self, label: Any, field: TField, floating: bool = False) -> None:
        """`floating` põe o rótulo dentro do campo."""
        self.add_field(field)
        self._rows.append({"label": texto_do_rotulo(label), "field": field, "floating": floating})

    def add_row_content(self, content: Any) -> None:
        self._rows.append({"content": content})

    def add_action(
        self, label: Any, action: TAction, icon: str | None = "fa:save", name: str | None = None
    ) -> TButton:
        botao = botao_do_formulario(self._name, label, action, icon, name)
        self._actions.append(botao)
        return botao

    def add_footer_action(
        self, label: Any, action: TAction, icon: str | None = "fa:save", name: str | None = None
    ) -> TButton:
        botao = botao_do_formulario(self._name, label, action, icon, name)
        self._footer_actions.append(botao)
        return botao

    def add_footer_action_link(self, label: Any, action: TAction, icon: str | None = "fa:save") -> Any:
        """Link que só navega, sem mandar o formulário."""
        from nucleo.widget.util.taction_link import TActionLink

        atalho = TActionLink(texto_do_rotulo(label), action, icon=icon)
        self._footer_actions.append(atalho)
        return atalho

    def get_actions(self) -> list[TButton]:
        return self._actions

    @staticmethod
    def _linha(linha: dict[str, Any]) -> dict[str, Any]:
        if "content" in linha:
            return {"kind": "content", "children": desenhar([linha["content"]])}
        return {"kind": "field", **linha, "field": linha["field"].show()}

    def _props(self) -> dict[str, Any]:
        return {
            "name": self._name,
            "title": self._title,
            "rows": [self._linha(linha) for linha in self._rows],
            "actions": desenhar(self._actions),
            "footer_actions": desenhar(self._footer_actions) or None,
        }
