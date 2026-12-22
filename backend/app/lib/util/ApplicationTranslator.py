"""Tradutor das mensagens da aplicação, em app/config/translations.json.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import json
import re
from functools import cache
from pathlib import Path

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator

_ARQUIVO = Path(__file__).resolve().parents[2] / "config" / "translations.json"


@cache
def _mensagens() -> dict[str, dict[str, dict[str, str]]]:
    """`{idioma de origem: {texto: {idioma: texto}}}`."""
    indice: dict[str, dict[str, dict[str, str]]] = {}
    for mensagem in json.loads(_ARQUIVO.read_text("utf-8")):
        for idioma, texto in mensagem.items():
            indice.setdefault(idioma, {})[texto] = mensagem
    return indice


class ApplicationTranslator:
    @staticmethod
    def set_language(lang: str | None) -> None:
        AdiantiCoreTranslator.set_language(lang)

    @staticmethod
    def get_language() -> str:
        return AdiantiCoreTranslator.get_language()

    @classmethod
    def translate(cls, word: str, *params: object, source_language: str = "en") -> str:
        """Traduz e troca ^1, ^2... pelos parâmetros. O que não for da aplicação é do Núcleo."""
        mensagem = _mensagens().get(source_language, {}).get(word)
        if mensagem is None:
            return AdiantiCoreTranslator.translate(word, *params)
        texto = mensagem.get(cls.get_language(), word)
        for indice, valor in enumerate(params, start=1):
            if valor is not None:
                texto = texto.replace(f"^{indice}", str(valor))
        return texto

    @classmethod
    def translate_template(cls, template: str) -> str:
        """Traduz `_t{Users}` e `_tf{Usuários, pt}` dentro de um modelo."""
        template = re.sub(
            r"_tf\{(.*?), (\w+)\}", lambda x: cls.translate(x[1], source_language=x[2]), template
        )
        return re.sub(r"_t\{(.*?)\}", lambda x: cls.translate(x[1]), template)


_t = ApplicationTranslator.translate
