"""Consulta ao menu.xml: caminho de cada página, programas e módulos.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Iterable
from pathlib import Path

from nucleo.widget.menu.arquivo_xml import filho, ler_menu, rotulo, submenu


class TMenuParser:
    def __init__(self, xml_file: str | Path) -> None:
        self._raiz = ler_menu(xml_file)
        self._paths: dict[str, list[str]] = {}
        self._parse(self._raiz.findall("menuitem"), [])

    def _parse(self, itens: Iterable[ET.Element], caminho: list[str]) -> None:
        for item in itens:
            aqui = [*caminho, rotulo(item.get("label") or "")]
            self._parse(submenu(item), aqui)
            classe = filho(item, "action").partition("#")[0]
            if classe:
                self._paths[classe] = aqui

    def get_indexed_programs(self) -> dict[str, str]:
        """`{classe: "Módulo > Programa"}`, com os dois últimos níveis."""
        return {classe: " > ".join(caminho[-2:]) for classe, caminho in self._paths.items()}

    def get_path(self, controller: str) -> list[str] | None:
        return self._paths.get(controller)

    def get_modules(self) -> dict[str, str]:
        """Itens que têm submenu, com o rótulo como está no arquivo."""
        com_menu = [item for item in self._raiz.iter("menuitem") if item.find("menu") is not None]
        return {item.get("label") or "": item.get("label") or "" for item in com_menu}

    def module_exists(self, module: str) -> bool:
        return module in self.get_modules()
