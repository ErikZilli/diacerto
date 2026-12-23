"""Tradutor das mensagens do framework (pt, en, es, fr, de, it).

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from nucleo.core._mensagens import MENSAGENS
from nucleo.core._mensagens_fr_de_it import FR_DE_IT
from nucleo.core.contexto import estado_requisicao, requisicao_atual

IDIOMAS = ("en", "pt", "es", "fr", "de", "it")
_padrao = "pt"
_idioma = estado_requisicao("nucleo_idioma")


class AdiantiCoreTranslator:
    @classmethod
    def set_language(cls, lang: str | None) -> None:
        """Idioma da requisição. Aceita "auto,pt": usa o do navegador, com pt de reserva."""
        escolhido = cls._resolver(lang)
        if escolhido:
            _idioma.set(escolhido)

    @classmethod
    def set_default_language(cls, lang: str | None) -> None:
        """Idioma de todo o processo, definido na partida pela configuração."""
        global _padrao
        _padrao = cls._resolver(lang) or _padrao

    @staticmethod
    def _resolver(lang: str | None) -> str | None:
        lang = str(lang or "")
        if lang.startswith("auto"):
            _, _, lang = lang.partition(",")
            navegador = requisicao_atual().headers.get("Accept-Language", "")[:2].lower()
            if navegador in IDIOMAS:
                lang = navegador
        lang = lang.strip()
        return lang if lang in IDIOMAS else None

    @staticmethod
    def get_language() -> str:
        return _idioma.get() or _padrao

    @classmethod
    def translate(cls, word: str, *params: object) -> str:
        """Traduz a mensagem (chave em inglês) e troca ^1, ^2... pelos parâmetros."""
        if word not in MENSAGENS:
            return f"Message not found: {word}"
        idioma = cls.get_language()
        textos = (word, *MENSAGENS[word], *FR_DE_IT.get(word, (word,) * 3))
        mensagem = textos[IDIOMAS.index(idioma)]
        for indice, valor in enumerate(params, start=1):
            if valor is not None:
                mensagem = mensagem.replace(f"^{indice}", str(valor))
        return mensagem
