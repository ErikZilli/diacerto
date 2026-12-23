"""Tradutor das mensagens que vêm com o template, em app/config/translations.json.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from functools import cache
from pathlib import Path

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator

CONFIG = Path(__file__).resolve().parents[2] / "config"


@cache
def _mensagens(arquivo: Path) -> dict[str, dict[str, dict[str, str]]]:
    """`{idioma de origem: {texto: {idioma: texto}}}`. Sem o arquivo, vazio."""
    indice: dict[str, dict[str, dict[str, str]]] = {}
    for mensagem in json.loads(arquivo.read_text("utf-8")) if arquivo.is_file() else ():
        for idioma, texto in mensagem.items():
            indice.setdefault(idioma, {})[texto] = mensagem
    return indice


def procurar(arquivo: Path, word: str, params: tuple[object, ...], source_language: str) -> str | None:
    """A mensagem no idioma atual, com ^1, ^2... trocados pelos parâmetros, ou None."""
    mensagem = _mensagens(arquivo).get(source_language, {}).get(word)
    if mensagem is None:
        return None
    texto = mensagem.get(AdiantiCoreTranslator.get_language(), word)
    for indice, valor in enumerate(params, start=1):
        if valor is not None:
            texto = texto.replace(f"^{indice}", str(valor))
    return texto


def traduzir_modelo(template: str, traduzir: Callable[..., str]) -> str:
    """Troca `_t{Users}` e `_tf{Usuários, pt}` dentro de um modelo."""
    template = re.sub(r"_tf\{(.*?), (\w+)\}", lambda x: traduzir(x[1], source_language=x[2]), template)
    return re.sub(r"_t\{(.*?)\}", lambda x: traduzir(x[1]), template)


class AdiantiTemplateTranslator:
    ARQUIVO = CONFIG / "translations.json"

    @staticmethod
    def set_language(lang: str | None) -> None:
        AdiantiCoreTranslator.set_language(lang)

    @staticmethod
    def get_language() -> str:
        return AdiantiCoreTranslator.get_language()

    @classmethod
    def translate(cls, word: str, *params: object, source_language: str = "en") -> str | None:
        """None quando a mensagem não é do template."""
        return procurar(cls.ARQUIVO, word, params, source_language)

    @classmethod
    def translate_template(cls, template: str) -> str:
        return traduzir_modelo(
            template, lambda word, **origem: cls.translate(word, **origem) or f"Message not found: {word}"
        )
