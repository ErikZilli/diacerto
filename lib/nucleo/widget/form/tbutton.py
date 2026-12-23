"""Botão que executa uma ação com os dados do formulário.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.control.taction import TAction
from nucleo.util.std_class import to_text
from nucleo.widget.form.acao_do_campo import nome_de_funcao
from nucleo.widget.form.tfield import TField


class TButton(TField):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._action: TAction | None = None
        self._icon: str | None = None
        self._class: str | None = None
        self._post = True
        self._close_window = False
        self._principal = False
        self._function: str | None = None

    @classmethod
    def create(cls, name: str, callback: Any, label: str, image: str | None = None) -> TButton:
        botao = cls(name)
        botao.set_action(TAction(callback), label)
        botao.set_image(image)
        return botao

    def set_action(self, action: TAction, label: str | None = None, post: bool = True) -> None:
        """`post=False` só navega, sem mandar o formulário (é o add_action_link)."""
        self._action, self._post = action, post
        if label is not None:
            self._label = label

    def get_action(self) -> TAction | None:
        return self._action

    def add_function(self, function: str) -> None:
        """Função registrada no React, chamada no clique, antes da ação."""
        self._function = nome_de_funcao(function)

    def set_image(self, image: str | None) -> None:
        self._icon = image

    def set_close_window(self) -> None:
        """Fecha a janela de cima ao clicar, antes de executar a ação."""
        self._close_window = True

    def set_default(self) -> None:
        """É o botão que o Enter aciona em um TForm. No BootstrapFormBuilder já é a primeira ação."""
        self._principal = True

    def add_style_class(self, class_name: str) -> None:
        self._class = f"{self._class} {class_name}" if self._class else class_name

    def _props(self) -> dict[str, Any]:
        return {
            "name": self._name,
            "label": self._label,
            "icon": self._icon,
            "class": self._class,
            "tip": self._tip,
            "action": self._action.to_json(post=self._post) if self._action else None,
            "function": self._function,
            "form": self._form_name or None,
            "close_window": self._close_window or None,
            "principal": self._principal or None,
        }


def texto_do_rotulo(rotulo: Any) -> str:
    """Aceita texto ou um TLabel."""
    return to_text(rotulo.get_value() if hasattr(rotulo, "get_value") else rotulo)


def botao_do_formulario(
    form_name: str,
    label: Any,
    action: TAction | str,
    icon: str | None = None,
    name: str | None = None,
    post: bool = True,
) -> TButton:
    """`action` é uma ação ou o nome de uma função registrada no React."""
    texto = texto_do_rotulo(label)
    botao = TButton(name or f"btn_{texto.lower().replace(' ', '_')}")
    if isinstance(action, TAction):
        botao.set_action(action, texto, post)
    else:
        botao.set_label(texto)
        botao.add_function(action)
    botao.set_image(icon)
    botao.set_form_name(form_name)
    return botao
