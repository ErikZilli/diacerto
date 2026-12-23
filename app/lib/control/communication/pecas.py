"""Peças das telas de Comunicação.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from datetime import datetime
from html import unescape
from typing import Any

from app.lib.util.ApplicationTranslator import _t
from app.model.apoio import data_e_hora
from nucleo.control import TAction
from nucleo.core.relogio import agora
from nucleo.util.html_seguro import limpar_html
from nucleo.widget.base import TElement
from nucleo.widget.form import TLabel
from nucleo.widget.form.tfield import TField
from nucleo.widget.template.leitor import ler_html
from nucleo.widget.util import TActionLink
from nucleo.wrapper import BootstrapFormBuilder


class TextoRico(TElement):
    """HTML escrito por uma pessoa. Passa pela limpeza de novo ao mostrar: o banco pode ter coisa antiga."""

    def __init__(self, html: Any) -> None:
        super().__init__("div")
        self._html = html

    def show(self, param: Any = None) -> dict[str, Any] | None:
        caixa = TElement.tag("div", None, {"class": "texto-rico"}).show() or {}
        return {**caixa, "children": ler_html(limpar_html(self._html))}


_BLOCO = re.compile(r"</?(?:p|div|li|br|h[1-6]|tr|td|th|blockquote|pre)\b[^>]*>")


def so_texto(html: Any, maximo: int = 200) -> str:
    """O começo do HTML, sem marcação."""
    # depois da limpeza, todo `<` que sobra é de marcação
    corrido = re.sub(r"<[^>]*>", "", _BLOCO.sub(" ", limpar_html(html) or ""))
    texto = " ".join(unescape(corrido).split())
    return texto if len(texto) <= maximo else f"{texto[:maximo].rstrip()}…"


def empilhar(form: BootstrapFormBuilder, rotulo: str, campo: TField) -> None:
    """Rótulo em cima do campo. Vai também no campo, para o leitor de tela."""
    campo.set_label(rotulo)
    form.add_fields([TLabel(rotulo)])
    form.add_fields([campo])


def com_resumo(titulo: Any, html: Any, maximo: int, acao: TAction | None = None) -> TElement:
    """Título, que abre a ação, com o começo do texto embaixo."""
    nome = TActionLink(str(titulo or ""), acao) if acao else str(titulo or "")
    caixa = TElement.tag("div", TElement.tag("b", nome), {"class": "resumo"})
    caixa.add(TElement.tag("small", so_texto(html, maximo)))
    return caixa


def quanto_tempo(momento: Any) -> str:
    """`há 5 min`. Depois de uma semana, a data."""
    if not momento:
        return ""
    minutos = int((agora().replace(tzinfo=None) - datetime.fromisoformat(str(momento))).total_seconds()) // 60
    if minutos < 1:
        return str(_t("now"))
    for limite, divisor, texto in ((60, 1, "^1 min ago"), (1440, 60, "^1 h ago"), (10080, 1440, "^1 d ago")):
        if minutos < limite:
            return str(_t(texto, minutos // divisor))
    return data_e_hora(momento)[:10]


def duas_colunas(lado: Any, principal: Any, principal_antes: bool = False) -> TElement:
    """No celular fica um embaixo do outro: o lado em cima, a não ser com `principal_antes`."""
    caixa = TElement.tag(
        "div", None, {"class": f"duas-colunas{' principal-antes' if principal_antes else ''}"}
    )
    caixa.add(lado, principal)
    return caixa


def lista_de_links(itens: Iterable[tuple[str, str, TAction, bool]]) -> TElement:
    """Cada item é `(rótulo, ícone, ação, aberto agora?)`."""
    lista = TElement.tag("ul", None, {"class": "lista-de-links"})
    for rotulo, icone, acao, atual in itens:
        link = TActionLink(rotulo, acao, icon=icone)
        if atual:
            link.add_style_class("atual")
        lista.add(TElement.tag("li", link))
    return lista


def ficha(*campos: tuple[str, Any]) -> TElement:
    """Rótulo e valor, um embaixo do outro. Sem valor, o par não aparece."""
    lista = TElement.tag("dl", None, {"class": "dados"})
    for rotulo, valor in campos:
        if valor not in (None, ""):
            lista.add(TElement.tag("dt", rotulo), TElement.tag("dd", valor))
    return lista
