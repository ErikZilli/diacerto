"""Painel com título, corpo e rodapé.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any, Self

from nucleo.control.taction import TAction
from nucleo.widget.base.telement import TElement, desenhar
from nucleo.widget.form.tbutton import TButton
from nucleo.widget.form.tlabel import TLabel


class TPanelGroup(TElement):
    def __init__(self, title: str | None = None) -> None:
        super().__init__("div")
        self._title = title
        self._header = TElement("div")
        self._footer = TElement("div")
        self._collapsed = False

    @classmethod
    def pack(cls, title: str | None, element: Any, footer: Any = None) -> Self:
        painel = cls(title)
        painel.add(element)
        if footer is not None:
            painel.add_footer(footer)
        return painel

    def set_title(self, title: str) -> None:
        self._title = title

    def collapse(self) -> None:
        """Começa fechado, com um botão para abrir."""
        self._collapsed = True

    def add(self, *children: Any) -> None:
        """Os botões de um BootstrapFormWrapper vão para o rodapé."""
        super().add(*children)
        for filho in children:
            soltar = getattr(filho, "detach_action_buttons", None)
            if soltar is not None:
                self._footer.add(*soltar())

    def add_header_widget(self, widget: Any) -> Any:
        self._header.add(widget)
        return widget

    def add_header_action_link(
        self, label: str | TLabel, action: TAction, icon: str | None = "fa:save"
    ) -> TButton:
        """Botão que só navega."""
        texto = label.get_value() if isinstance(label, TLabel) else label
        botao = TButton(f"btn_{action.get_action()[1]}_{len(self._header.get_children())}")
        botao.set_action(action, texto, post=False)
        botao.set_image(icon)
        self._header.add(botao)
        return botao

    def add_footer(self, footer: Any) -> None:
        self._footer.add(footer)

    def get_header(self) -> TElement:
        return self._header

    def get_body(self) -> TElement:
        return self

    def get_footer(self) -> TElement:
        return self._footer

    def _props(self) -> dict[str, Any]:
        return {
            "title": self._title,
            "header_actions": desenhar(self._header.get_children()) or None,
            "footer": desenhar(self._footer.get_children()) or None,
            "collapsible": self._collapsed or None,
            "collapsed": self._collapsed or None,
        }
