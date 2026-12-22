"""Item de menu.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any
from urllib.parse import parse_qsl

from nucleo.control.taction import TAction
from nucleo.widget.base.telement import TElement, desenhar
from nucleo.widget.menu.arquivo_xml import rotulo

if TYPE_CHECKING:
    from nucleo.widget.menu.tmenu import TMenu


class TMenuItem(TElement):
    def __init__(
        self, label: str, action: str | TAction | None, image: str | None = None, level: int = 0
    ) -> None:
        """`action` é TAction ou o texto do menu.xml.

        No texto: `Classe`, `Classe#method=on_ver&id=1`, um endereço http(s) ou `\\` e um endereço relativo.
        """
        super().__init__("li")
        self._label, self._action, self._image, self._level = label, action, image, level
        self._menu: TMenu | None = None
        self._right: Any = None

    def get_action(self) -> str | TAction | None:
        return self._action

    def set_action(self, action: str | TAction | None) -> None:
        self._action = action

    def get_label(self) -> str:
        return self._label

    def set_label(self, label: str) -> None:
        self._label = label

    def get_image(self) -> str | None:
        return self._image

    def set_image(self, image: str | None) -> None:
        self._image = image

    def get_menu(self) -> TMenu | None:
        return self._menu

    def set_menu(self, menu: TMenu) -> None:
        self._menu = menu

    def get_level(self) -> int:
        return self._level

    def set_right_widget(self, widget: Any) -> None:
        self._right = widget

    def _destino(self) -> dict[str, Any]:
        if isinstance(self._action, TAction):
            return {"action": self._action.to_json()}
        texto = self._action or ""
        if texto.startswith(("http://", "https://")):
            return {"url": texto}
        if texto.startswith("\\"):
            return {"url": texto[1:]}
        if not texto:
            return {}
        classe, _, resto = texto.replace("#", "&").partition("&")
        params: dict[str, Any] = dict(parse_qsl(resto, keep_blank_values=True))
        acao = {"class": classe, "method": params.pop("method", None), "params": params}
        return {"action": {chave: valor for chave, valor in acao.items() if valor}}

    def _props(self) -> dict[str, Any]:
        direita = desenhar([self._right])
        return {
            "label": rotulo(self._label),
            "icon": self._image or None,
            **self._destino(),
            "right": direita[0] if direita else None,
            "items": desenhar(self._menu.get_menu_items()) if self._menu else None,
        }
