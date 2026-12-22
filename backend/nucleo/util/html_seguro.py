"""Limpa HTML digitado por pessoa antes de gravar. As mesmas regras do cliente (html.ts)."""

from __future__ import annotations

import re
from html import escape, unescape
from typing import Any

import nh3

from nucleo.util.endereco import endereco_seguro

_TAGS = set(
    "a b blockquote br code div em h1 h2 h3 h4 hr i img li ol p pre s span strike strong sub sup table "
    "tbody td th thead tr u ul".split()
)
_ATRIBUTOS = {"*": {"title", "align", "colspan", "rowspan"}, "a": {"href"}, "img": {"src", "alt"}}

FUNDO = 100  # marcas uma dentro da outra. Quem monta a página desce uma por uma, e muitas derrubam o pedido
MARCAS = 20_000  # o tempo da limpeza cresce com o quadrado do fundo: daqui para cima, só o texto
_VAZIAS = frozenset(("br", "hr", "img"))
# o texto e os atributos saem da limpeza com `<` escapado, mas o atributo pode ter `>`
_MARCA = re.compile(r'<(/?)([a-z][a-z\d]*)((?:\s+[\w-]+="[^"]*")*)\s*>')


def _conferir(tag: str, atributo: str, valor: str) -> str | None:
    if atributo in ("href", "src"):
        return endereco_seguro(valor, imagem=tag == "img")
    return valor


def limpar_html(valor: Any) -> str:
    """Tira script, evento, estilo e tudo o que não está na lista permitida, e as marcas abaixo do limite de fundo. O texto fica."""
    html = str(valor or "")
    if len(re.findall("<[a-zA-Z]", html)) > MARCAS:
        return escape(unescape(re.sub(r"<[^<>]*>", " ", html)))
    limpo = nh3.clean(
        html,
        tags=_TAGS,
        attributes=_ATRIBUTOS,
        attribute_filter=_conferir,
        url_schemes={"http", "https", "mailto", "tel", "data"},
    )
    return _sem_fundo(limpo)


def _sem_fundo(limpo: str) -> str:
    """O que sai da limpeza abre e fecha certo: basta contar."""
    fundo = 0

    def trocar(marca: re.Match[str]) -> str:
        nonlocal fundo
        fecha, tag, _ = marca.groups()
        if tag in _VAZIAS:
            return marca[0]
        if fecha:
            fundo -= 1
            return marca[0] if fundo < FUNDO else ""
        fundo += 1
        return marca[0] if fundo <= FUNDO else ""

    return _MARCA.sub(trocar, limpo)
