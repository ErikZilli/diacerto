"""Conversões de texto: caixa, acento, codificação, slug e trechos entre marcadores.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

# Letras que não se decompõem em base + acento
_ESPECIAIS = {
    "Æ": "AE", "æ": "ae", "Ǽ": "AE", "ǽ": "ae", "Œ": "OE", "œ": "oe", "Ĳ": "IJ", "ĳ": "ij",
    "Ð": "D", "Đ": "D", "đ": "d", "Ø": "O", "ø": "o", "Ǿ": "O", "ǿ": "o", "Ħ": "H", "ħ": "h",
    "ı": "i", "Ŀ": "L", "ŀ": "l", "Ł": "L", "ł": "l", "ŉ": "n", "Ŧ": "T", "ŧ": "t",
    "ß": "s", "ſ": "s", "ƒ": "f",
}  # fmt: skip

# Diferenças do slug em relação ao remove_accent, mantidas da origem
_SLUG = {"Đ": "Dj", "đ": "dj", "Æ": "A", "æ": "a", "Þ": "B", "ß": "Ss", "ð": "o", "þ": "b"}


class AdiantiStringConversion:
    @staticmethod
    def utf8_encode(string: bytes | str) -> str:
        """Bytes em ISO-8859-1 para texto. Texto do Python já é Unicode e volta igual."""
        return string.decode("iso-8859-1") if isinstance(string, bytes) else str(string)

    @staticmethod
    def utf8_decode(string: bytes | str) -> bytes:
        """Texto para bytes em ISO-8859-1. O que não couber vira "?"."""
        if isinstance(string, bytes):
            string = string.decode("utf-8", "replace")
        return string.encode("iso-8859-1", "replace")

    @staticmethod
    def camel_case_from_underscore(string: str, spaces: bool = False) -> str:
        palavras = [p.strip() for p in string.lower().split("_")]
        return (" " if spaces else "").join(p[:1].upper() + p[1:] for p in palavras).strip()

    @staticmethod
    def underscore_from_camel_case(string: str, spaces: bool = False) -> str:
        saida = re.sub(r"([a-z])([A-Z])", r"\1_\2", string).lower()
        return saida.strip().replace(" ", "_") if spaces else saida

    @staticmethod
    def remove_accent(string: str) -> str:
        return "".join(_sem_acento(letra) for letra in string)

    @staticmethod
    def assure_unicode(content: Any) -> Any:
        """Garante texto: bytes são lidos como UTF-8 e, se não forem, como ISO-8859-1."""
        if not isinstance(content, bytes):
            return content
        try:
            return content.decode("utf-8")
        except UnicodeDecodeError:
            return content.decode("iso-8859-1")

    @classmethod
    def assure_iso(cls, content: Any) -> Any:
        """Garante bytes em ISO-8859-1. Bytes que já não são UTF-8 voltam como estão."""
        if isinstance(content, bytes):
            try:
                content = content.decode("utf-8")
            except UnicodeDecodeError:
                return content
        return cls.utf8_decode(content) if isinstance(content, str) else content

    @classmethod
    def slug(cls, content: Any, separator: str = "-", tolower: bool = True) -> str:
        texto = str(cls.assure_unicode(content))
        texto = cls.remove_accent("".join(_SLUG.get(letra, letra) for letra in texto))
        if tolower:
            texto = texto.lower()
        texto = re.sub(r"[^a-zA-Z0-9_\s-]", "", texto, flags=re.ASCII)
        texto = re.sub(r"[\s-]+", " ", texto).strip()
        return re.sub(r"[\s_]", lambda _: separator, texto)

    @staticmethod
    def replace_between(
        string: str, needle_start: str, needle_end: str, replacement: str, include_limits: bool = True
    ) -> str:
        """Troca o trecho entre os marcadores. `include_limits=False` troca também os marcadores."""
        trecho = _localizar(string, needle_start, needle_end, include_limits)
        return string if trecho is None else string[: trecho[0]] + replacement + string[trecho[1] :]

    @staticmethod
    def get_between(string: str, needle_start: str, needle_end: str, include_limits: bool = True) -> str:
        """Devolve o trecho entre os marcadores. `include_limits=False` devolve com os marcadores."""
        trecho = _localizar(string, needle_start, needle_end, include_limits)
        return "" if trecho is None else string[trecho[0] : trecho[1]]


def _sem_acento(letra: str) -> str:
    if letra in _ESPECIAIS:
        return _ESPECIAIS[letra]
    base = unicodedata.normalize("NFD", letra)[0]
    return base if base.isascii() else letra


def _localizar(string: str, inicio: str, fim: str, so_o_miolo: bool) -> tuple[int, int] | None:
    pos = string.find(inicio)
    if pos < 0:
        return None
    comeco = pos + (len(inicio) if so_o_miolo else 0)
    final = string.find(fim, comeco)
    if final < 0:
        return None
    return comeco, final if so_o_miolo else final + len(fim)
