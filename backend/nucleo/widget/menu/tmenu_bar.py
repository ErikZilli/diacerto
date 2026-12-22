"""Barra de menu.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from pathlib import Path

from nucleo.widget.menu.arquivo_xml import ler_menu
from nucleo.widget.menu.tmenu import Permissao, TMenu


class TMenuBar(TMenu):
    @classmethod
    def new_from_xml(cls, xml_file: str | Path, permission_callback: Permissao | None = None) -> TMenuBar:
        return cls(ler_menu(xml_file).findall("menuitem"), permission_callback, 0)
