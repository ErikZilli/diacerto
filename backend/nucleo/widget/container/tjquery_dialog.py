"""Janela solta, montada dentro de um método: `dialogo.add(...); dialogo.show()`.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.control.taction import TAction
from nucleo.control.twindow import TWindow
from nucleo.widget.form.acao_do_campo import exigir_estatica
from nucleo.widget.form.tbutton import TButton


class TJQueryDialog(TWindow):
    """Usa o mesmo comando do TWindow. O nome dela para fechar é o `get_id()`."""

    def __init__(self) -> None:
        super().__init__()
        self.set_is_wrapped(True)
        self._ok = True
        self._actions: list[TButton] = []

    def set_id(self, id: str) -> None:
        self._id = id

    def set_use_ok_button(self, bool: bool) -> None:
        self._ok = bool

    def add_action(self, label: str, action: TAction) -> None:
        """Botão no rodapé: fecha a janela e executa a ação."""
        botao = TButton(f"btn_{self._id}_{len(self._actions)}")
        botao.set_action(action, label)
        botao.set_close_window()
        self._actions.append(botao)

    def set_close_action(self, action: TAction) -> None:
        super().set_close_action(exigir_estatica(action, "TJQueryDialog.set_close_action"))

    def get_class_name(self) -> str:
        return self._id

    def close(self) -> None:
        self.close_by_id(self._id)

    @staticmethod
    def close_by_id(id: str) -> None:
        TWindow.close_window(id)

    @staticmethod
    def close_latest() -> None:
        TWindow.close_window()

    def show(self, param: Any = None) -> dict[str, Any] | None:
        botoes = list(self._actions)
        if self._ok:
            ok = TButton(f"btn_{self._id}_ok")
            ok.set_label("OK")
            ok.set_close_window()
            botoes.append(ok)
        conteudo = self._children
        self._children = [*conteudo, *botoes]
        try:
            return super().show(param)
        finally:
            self._children = conteudo
