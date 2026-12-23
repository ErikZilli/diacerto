"""Documento para imprimir ou guardar em PDF pelo navegador, a partir de app/resources/report.html.

O arquivo sai completo, com o estilo dentro. Texto entra escapado; marcação, só por um THtmlRenderer.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import re
from html import escape
from pathlib import Path

from app.lib.util.ApplicationTranslator import ApplicationTranslator
from nucleo.control import TPage
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.arquivos import novo_arquivo_de_saida
from nucleo.core.excecoes import NucleoError
from nucleo.util.endereco import cor_segura
from nucleo.widget.template import THtmlRenderer

_RECURSOS = Path(__file__).resolve().parents[2] / "resources"
_PADRAO = {
    "font_size": "12px",
    "header_size": "40",
    "header_background": "#f5f5f5",
    "header_border_color": "#c8cdd3",
    "footer_size": "25",
    "footer_background": "#f5f5f5",
    "footer_border_color": "#c8cdd3",
    "row_background": "#f7f8fa",
}
_MARGEM = 25


class ApplicationReport:
    def __init__(self, title: str) -> None:
        self._title = title
        self._header = self._footer = ""
        self._content: list[str] = []
        self._options = dict(_PADRAO)

    def set_header(self, content: str | THtmlRenderer) -> None:
        """Repetido no alto de cada folha."""
        self._header = _html(content)

    def set_footer(self, content: str | THtmlRenderer) -> None:
        self._footer = _html(content)

    def add(self, content: str | THtmlRenderer) -> None:
        self._content.append(_html(content))

    def set_option(self, name: str, value: str | int) -> None:
        """`font_size`, `header_size`, `footer_size`, `row_background`, `header_background`..."""
        texto = str(value)
        if name.endswith(("background", "color")):
            valido = cor_segura(texto) is not None
        else:
            valido = bool(re.fullmatch(r"\d+(\.\d+)?(px|pt|em)?" if name == "font_size" else r"\d+", texto))
        if name not in _PADRAO or not valido:
            raise NucleoError(
                AdiantiCoreTranslator.translate(
                    "Invalid parameter (^1) in ^2", f"{name}: {texto}", "ApplicationReport"
                )
            )
        self._options[name] = texto

    def get_contents(self) -> str:
        alto = int(self._options["header_size"]) + 15 if self._header else 0
        baixo = int(self._options["footer_size"]) + 15 if self._footer else 0
        partes = {
            **self._options,
            "language": ApplicationTranslator.get_language(),
            "title": escape(self._title),
            "styles": (_RECURSOS / "styles-print.css").read_text("utf-8"),
            "top_margin": str(_MARGEM + alto),
            "bottom_margin": str(_MARGEM + baixo),
            "header_offset": str(alto),
            "footer_offset": str(baixo),
            "header": f"<header>{self._header}</header>" if self._header else "",
            "footer": f"<footer>{self._footer}</footer>" if self._footer else "",
            "content": "\n".join(self._content),
        }
        modelo = (_RECURSOS / "report.html").read_text("utf-8")
        # uma passada só: {title} escrito no conteúdo continua texto
        return re.sub(r"\{(\w+)\}", lambda achado: partes.get(achado[1], achado[0]), modelo)

    def save(self) -> Path:
        arquivo = novo_arquivo_de_saida("html")
        arquivo.write_text(self.get_contents(), "utf-8")
        return arquivo

    def open(self) -> None:
        """Baixa o documento. A pessoa abre e imprime."""
        TPage.open_file(self.save(), f"{self._title}.html")


def _html(conteudo: str | THtmlRenderer) -> str:
    return conteudo.get_contents() if isinstance(conteudo, THtmlRenderer) else escape(conteudo)
