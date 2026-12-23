"""Janela por cima da página.

Pedida pelo navegador, vai em `page` com `target: window`. Criada dentro de um método com
`TWindow.create(...)`, `show()` emite o comando `open_window`.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import secrets
from typing import TYPE_CHECKING, Any, Self

from nucleo.control.adianti_controller import AdiantiController
from nucleo.control.adianti_page_control_trait import AdiantiPageControlTrait
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.contexto import emitir_comando, requisicao_atual
from nucleo.core.excecoes import NucleoError
from nucleo.core.json_contrato import para_json
from nucleo.widget.base.telement import TElement

if TYPE_CHECKING:
    from nucleo.control.taction import TAction


class TWindow(AdiantiPageControlTrait, TElement, AdiantiController):
    def __init__(self, param: Any = None) -> None:
        super().__init__("div")
        self._id = f"window_{secrets.token_hex(5)}"
        self._title = ""
        self._close_action: TAction | None = None
        self._window: dict[str, Any] = {"width": 1000, "height": 500}

    @classmethod
    def create(cls, title: str, width: float | None, height: float | None, params: Any = None) -> Self:
        janela = cls(params)
        janela.set_is_wrapped(True)
        janela.set_title(title)
        janela.set_size(width, height)
        return janela

    def get_id(self) -> str:
        return self._id

    def set_target_container(self, container: str | None) -> None:
        mensagem = "Use of target containers along with windows is not allowed"
        raise NucleoError(AdiantiCoreTranslator.translate(mensagem))

    def set_title(self, title: str) -> None:
        self._title = title

    def set_size(self, width: float | None, height: float | None) -> None:
        """Pixels, ou fração da tela se for menor que 1 (0.7 = 70%). None deixa o conteúdo decidir."""
        self.set_width(width)
        self.set_height(height)

    def set_width(self, width: float | None) -> None:
        self._window["width"] = _medida(width)

    def set_height(self, height: float | None) -> None:
        self._window["height"] = _medida(height)

    def set_min_width(self, percent: float, absolute: int) -> None:
        self._window["min_width"] = [_medida(percent), absolute]

    def set_max_width(self, percent: float, absolute: int) -> None:
        self._window["max_width"] = [_medida(percent), absolute]

    def set_max_height(self, percent: float, absolute: int) -> None:
        self._window["max_height"] = [_medida(percent), absolute]

    def set_position(self, x: int, y: int) -> None:
        self._window.update(x=x, y=y)

    def set_modal(self, modal: bool) -> None:
        self._window["modal"] = modal

    def set_stack_order(self, order: int) -> None:
        self._window["stack_order"] = order

    def set_dialog_class(self, class_name: str) -> None:
        self._window["class"] = class_name

    def remove_padding(self) -> None:
        self._window["padding"] = False

    def remove_title_bar(self) -> None:
        self._window["title_bar"] = False

    def disable_escape(self) -> None:
        self._window["escape"] = False

    def disable_scrolling(self) -> None:
        self._window["scrolling"] = False

    def enable_scrolling(self) -> None:
        self._window["scrolling"] = True

    def enable_mobile_full_screen(self) -> None:
        self._window["mobile_full_screen"] = True

    def set_close_action(self, action: TAction) -> None:
        self._close_action = action

    @staticmethod
    def block_ui(message: str | None = None) -> None:
        emitir_comando("script", function="block_ui", args=[message] if message else [])

    @staticmethod
    def un_block_ui() -> None:
        emitir_comando("script", function="unblock_ui", args=[])

    @staticmethod
    def close_window(name: str | None = None) -> None:
        """Fecha a janela de cima ou, com `name`, a daquela classe."""
        emitir_comando("close_window", **({"class": name} if name else {}))

    @staticmethod
    def close_window_by_name(name: str) -> None:
        TWindow.close_window(name)

    @staticmethod
    def close_all() -> None:
        """Fecha todas as janelas abertas."""
        emitir_comando("close_window", all=True)

    def get_page_info(self) -> dict[str, Any]:
        janela = {k: v for k, v in self._window.items() if v is not None}
        if self._close_action is not None:
            janela["close_action"] = self._close_action.to_json()
        return {"class": self.get_class_name(), "title": self._title, "target": "window", "window": janela}

    def _tipo(self) -> str:
        return "TPage"

    def show(self, param: Any = None) -> dict[str, Any] | None:
        principal = requisicao_atual().principal is self
        if not self.get_is_wrapped():
            self.run()
        arvore = super().show(param)
        if principal:
            return arvore
        emitir_comando("open_window", page=para_json({**self.get_page_info(), "tree": arvore}))
        return None


def _medida(valor: float | None) -> float | str | None:
    return f"{valor * 100:g}%" if isinstance(valor, float) and 0 < valor <= 1 else valor
