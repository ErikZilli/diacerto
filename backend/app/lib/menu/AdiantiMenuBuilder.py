"""Lê os arquivos de menu e devolve só o que a pessoa da sessão pode abrir.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from app.model.admin.SystemPermission import SystemPermission
from nucleo.widget.menu import TMenu, TMenuItem
from nucleo.widget.menu.arquivo_xml import filho, ler_menu, rotulo, submenu


class AdiantiMenuBuilder:
    CHECK_PERMISSION = staticmethod(SystemPermission.check_permission)

    @classmethod
    def parse(cls, file: str | Path) -> list[dict[str, Any]]:
        """Menu lateral, no formato de `menu` da casca (contrato, seção 6): `{label, icon, action, items}`."""
        return _itens(TMenu(ler_menu(file).findall("menuitem"), cls.CHECK_PERMISSION))

    @classmethod
    def parse_nav_bar(cls, file: str | Path) -> list[dict[str, Any]]:
        """Barra do topo ou do rodapé: igual ao menu, mais `title` e `mobile`. Sem o arquivo, lista vazia."""
        return cls._barra(ler_menu(file).findall("menuitem")) if Path(file).is_file() else []

    @classmethod
    def _barra(cls, elementos: Iterable[ET.Element]) -> list[dict[str, Any]]:
        itens = []
        for elemento in elementos:
            # o TMenu decide se o item aparece; daqui saem só os dados que ele não lê
            aceitos = _itens(TMenu([elemento], cls.CHECK_PERMISSION))
            if not aceitos:
                continue
            item = aceitos[0]
            item["label"] = item["label"] or rotulo(filho(elemento, "label"))
            item["title"] = rotulo(filho(elemento, "title")) or None
            item["mobile"] = filho(elemento, "mobile") != "N"
            if item.get("items"):
                item["items"] = cls._barra(submenu(elemento))
            itens.append({chave: valor for chave, valor in item.items() if valor is not None})
        return itens


def _itens(menu: TMenu) -> list[dict[str, Any]]:
    return [_item(item) for item in menu.get_menu_items()]


def _item(item: TMenuItem) -> dict[str, Any]:
    props = (item.show() or {})["props"]
    dentro = item.get_menu()
    dados = {chave: props.get(chave) for chave in ("label", "icon", "action", "url")}
    dados["items"] = _itens(dentro) if dentro else None
    return {chave: valor for chave, valor in dados.items() if valor is not None}
