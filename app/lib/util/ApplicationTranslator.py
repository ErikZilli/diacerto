"""Tradutor da aplicação. As mensagens do projeto ficam em app/config/translations-app.json e vencem as do
template (AdiantiTemplateTranslator), que vencem as do Núcleo.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from app.lib.util.AdiantiTemplateTranslator import (
    CONFIG,
    AdiantiTemplateTranslator,
    procurar,
    traduzir_modelo,
)
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator


class ApplicationTranslator:
    ARQUIVO = CONFIG / "translations-app.json"

    @staticmethod
    def set_language(lang: str | None) -> None:
        AdiantiCoreTranslator.set_language(lang)

    @staticmethod
    def get_language() -> str:
        return AdiantiCoreTranslator.get_language()

    @classmethod
    def translate(cls, word: str, *params: object, source_language: str = "en") -> str:
        """Traduz e troca ^1, ^2... pelos parâmetros."""
        texto = procurar(cls.ARQUIVO, word, params, source_language)
        if texto is None:
            texto = AdiantiTemplateTranslator.translate(word, *params, source_language=source_language)
        return AdiantiCoreTranslator.translate(word, *params) if texto is None else texto

    @classmethod
    def translate_template(cls, template: str) -> str:
        """Traduz `_t{Users}` e `_tf{Usuários, pt}` dentro de um modelo."""
        return traduzir_modelo(template, cls.translate)


_t = ApplicationTranslator.translate
