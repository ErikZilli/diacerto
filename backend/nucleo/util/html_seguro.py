"""Limpa HTML digitado por pessoa antes de gravar. As mesmas regras do cliente (html.ts)."""

from __future__ import annotations

from typing import Any

import nh3

from nucleo.util.endereco import endereco_seguro

_TAGS = set(
    "a b blockquote br code div em h1 h2 h3 h4 hr i img li ol p pre s span strike strong sub sup table "
    "tbody td th thead tr u ul".split()
)
_ATRIBUTOS = {"*": {"title", "align", "colspan", "rowspan"}, "a": {"href"}, "img": {"src", "alt"}}


def _conferir(tag: str, atributo: str, valor: str) -> str | None:
    if atributo in ("href", "src"):
        return endereco_seguro(valor, imagem=tag == "img")
    return valor


def limpar_html(valor: Any) -> str:
    """Tira script, evento, estilo e tudo o que não está na lista permitida."""
    return nh3.clean(
        str(valor or ""),
        tags=_TAGS,
        attributes=_ATRIBUTOS,
        attribute_filter=_conferir,
        url_schemes={"http", "https", "mailto", "tel", "data"},
    )
