"""Limpa HTML digitado por pessoa antes de gravar. As mesmas regras do cliente (html.ts)."""

from __future__ import annotations

import re
from html import escape, unescape
from typing import Any
from urllib.parse import urlsplit

import nh3

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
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

_ATRIBUTO = re.compile(r'([\w-]+)="([^"]*)"')


def _conferir(tag: str, atributo: str, valor: str) -> str | None:
    if atributo in ("href", "src"):
        return endereco_seguro(valor, imagem=tag == "img")
    return valor


def limpar_html(valor: Any) -> str:
    """Tira script, evento, estilo e tudo o que não está na lista permitida.

    As marcas abaixo do limite de fundo também saem, e o texto delas fica.
    Imagem de outro site vira link: carregada sozinha, ela contaria a quem mandou que a pessoa leu, e de onde.
    """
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
    return _arrumar(limpo)


def _arrumar(limpo: str) -> str:
    """O que sai da limpeza abre e fecha certo: basta contar."""
    fundo = 0
    em_link = False

    def trocar(marca: re.Match[str]) -> str:
        nonlocal fundo, em_link
        fecha, tag, atributos = marca.groups()
        if tag == "img":
            return _imagem(marca[0], atributos, em_link)
        if tag in _VAZIAS:
            return marca[0]
        if tag == "a":
            em_link = not fecha
        if fecha:
            fundo -= 1
            return marca[0] if fundo < FUNDO else ""
        fundo += 1
        return marca[0] if fundo <= FUNDO else ""

    return _MARCA.sub(trocar, limpo)


def _imagem(marca: str, atributos: str, em_link: bool) -> str:
    dados = {nome: unescape(valor) for nome, valor in _ATRIBUTO.findall(atributos)}
    # o navegador ignora espaço e controle no meio do endereço, e lê `\` como `/`
    endereco = re.sub(r"[\x00-\x20]", "", dados.get("src", "")).replace("\\", "/")
    if not endereco.startswith("//") and not re.match("https?:", endereco, re.IGNORECASE):
        return marca
    try:
        site = urlsplit(endereco).hostname or ""
    except ValueError:
        return ""
    rotulo = AdiantiCoreTranslator.translate("Image from another site: ^1", dados.get("alt") or site)
    if em_link:
        return escape(rotulo)
    # o mesmo `rel` que a limpeza põe nos outros links: o outro site não sabe de onde a pessoa veio
    return f'<a href="{escape(endereco)}" rel="noopener noreferrer">{escape(rotulo)}</a>'
