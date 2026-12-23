"""Código-fonte para ler e copiar. Vai em texto puro: quem colore é o cliente.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from nucleo.core.adianti_application_config import AdiantiApplicationConfig
from nucleo.util.adianti_string_conversion import AdiantiStringConversion
from nucleo.util.endereco import cor_segura
from nucleo.widget.base.telement import TElement

_PARTES = ("comment", "default", "keyword", "number", "string", "background")


class TSourceCode(TElement):
    def __init__(self) -> None:
        super().__init__("span")
        self._content = ""
        self._row_numbers = False
        self._strip_tags = False

    def load_file(self, file: str | Path) -> bool:
        """O caminho é do programador: nunca use um que veio do navegador."""
        arquivo = Path(file)
        if not arquivo.is_file():
            return False
        self.load_string(arquivo.read_bytes())
        return True

    def load_string(self, content: str | bytes) -> None:
        self._content = AdiantiStringConversion.assure_unicode(content)

    def strip_tags(self) -> None:
        """Tira a linha `<?php` do começo."""
        self._strip_tags = True

    def generate_row_numbers(self) -> None:
        self._row_numbers = True

    def get_contents(self) -> str:
        conteudo = self._content.replace("\r\n", "\n")
        return conteudo.replace("<?php\n", "", 1) if self._strip_tags else conteudo

    def _props(self) -> dict[str, Any]:
        return {
            "content": self.get_contents(),
            "row_numbers": self._row_numbers or None,
            "colors": _cores() or None,
        }


def _cores() -> dict[str, str]:
    """As da seção `highlight` da configuração. Cor inválida ou vazia fica como a de fábrica."""
    pedidas = AdiantiApplicationConfig.get().get("highlight") or {}
    cores = {nome: cor_segura(pedidas.get(nome)) for nome in _PARTES}
    return {nome: cor for nome, cor in cores.items() if cor}
