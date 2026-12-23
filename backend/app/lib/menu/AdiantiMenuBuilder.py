"""Lê os arquivos de menu e devolve só o que a pessoa da sessão pode abrir.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Collection
from pathlib import Path
from typing import Any

from app.lib.menu.AdiantiNavBarParser import AdiantiNavBarParser
from app.model.admin.SystemPermission import SystemPermission
from nucleo.widget.menu import TMenu, TMenuItem
from nucleo.widget.menu.arquivo_xml import ler_menu


class AdiantiMenuBuilder:
    CHECK_PERMISSION = staticmethod(SystemPermission.check_permission)

    @classmethod
    def parse(cls, file: str | Path) -> list[dict[str, Any]]:
        """Menu lateral, no formato de `menu` da casca (contrato, seção 6): `{label, icon, action, items}`."""
        return _itens(TMenu(ler_menu(file).findall("menuitem"), cls.CHECK_PERMISSION))

    @staticmethod
    def parse_nav_bar(file: str | Path, hidden: Collection[str] = ()) -> list[dict[str, Any]]:
        """Barra do topo ou do rodapé, em nós prontos. Sem o arquivo, lista vazia."""
        return AdiantiNavBarParser.parse(file, hidden)


def _itens(menu: TMenu) -> list[dict[str, Any]]:
    return [_item(item) for item in menu.get_menu_items()]


def _item(item: TMenuItem) -> dict[str, Any]:
    props = (item.show() or {})["props"]
    dentro = item.get_menu()
    dados = {chave: props.get(chave) for chave in ("label", "icon", "action", "url")}
    dados["items"] = _itens(dentro) if dentro else None
    return {chave: valor for chave, valor in dados.items() if valor is not None}
