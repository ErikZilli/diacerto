"""Leitura do menu.xml, comum ao TMenuBar e ao TMenuParser."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from nucleo.core.adianti_core_loader import AdiantiCoreLoader
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError
from nucleo.util.adianti_string_conversion import AdiantiStringConversion

_t = AdiantiCoreTranslator.translate


def ler_menu(xml_file: str | Path) -> ET.Element:
    """Aceita UTF-8 ou ISO-8859-1. DOCTYPE é recusado: é por ele que um XML define entidades."""
    caminho = Path(xml_file)
    if not caminho.is_file():
        raise NucleoError(f"{_t('File not found')}: {xml_file}")
    texto = str(AdiantiStringConversion.assure_unicode(caminho.read_bytes())).lstrip("\ufeff \r\n\t")
    if texto.startswith("<?xml"):  # o texto já está decodificado: a codificação declarada não vale mais
        texto = texto.partition("?>")[2]
    try:
        if "<!DOCTYPE" in texto.upper():
            raise ET.ParseError("DOCTYPE")
        return ET.fromstring(texto)
    except ET.ParseError as erro:
        raise NucleoError(f"{_t('Error')}: {xml_file} ({erro})") from None


def filho(item: ET.Element, nome: str) -> str:
    return (item.findtext(nome) or "").strip()


def submenu(item: ET.Element) -> list[ET.Element]:
    return item.findall("menu/menuitem")


def rotulo(texto: str) -> str:
    """`_t{Users}` e `_tf{Usuários}` são traduzidos pelo ApplicationTranslator da aplicação, se houver."""
    for inicio in ("_t{", "_tf{"):
        if texto.startswith(inicio) and texto.endswith("}"):
            palavra = texto[len(inicio) : -1]
            tradutor: Any = AdiantiCoreLoader.autoload("ApplicationTranslator")
            return str(tradutor.translate(palavra)) if tradutor is not None else palavra
    return texto
