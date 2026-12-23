"""Lê o HTML de um modelo e devolve nós do contrato. Só passa tag e atributo da lista permitida.

A lista é a mesma do cliente (lib/nucleo-react/ui/base/TElement.tsx).
"""

from __future__ import annotations

import re
from html.parser import HTMLParser
from typing import Any

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError
from nucleo.util.endereco import endereco_seguro
from nucleo.util.estilo_seguro import estilo_de_texto

No = dict[str, Any]

TAGS = frozenset(
    "a abbr b blockquote br caption code dd div dl dt em figcaption figure h1 h2 h3 h4 h5 h6 hr i img li "
    "mark ol p pre s section small span strong sub sup table tbody td tfoot th thead tr u ul".split()
)
VAZIAS = frozenset(("br", "hr", "img"))
_ATRIBUTO = re.compile(r"class|title|href|src|alt|role|colspan|rowspan|(aria|data)-[\w-]+", re.ASCII)
# Somem com tudo o que têm dentro. As outras fora da lista somem, mas o conteúdo fica.
_SOMEM = frozenset("script style iframe object svg math noscript template head title textarea select".split())
_EM_LINHA = frozenset("a abbr b code em i img mark s small span strong sub sup u".split())
_ESTRUTURA = frozenset("dl ol table tbody tfoot thead tr ul".split())
_FECHA = {  # abrir uma fecha a outra, como no navegador
    "li": ("li",),
    "p": ("p",),
    "dt": ("dt", "dd"),
    "dd": ("dt", "dd"),
    "td": ("td", "th"),
    "th": ("td", "th"),
    "tr": ("td", "th", "tr"),
}
_SECAO = re.compile(r"\[(/?)(.+)\]")
_CITACAO = re.compile(r"\{\{\s*(\w+(?:(?:->|\.)\w+)*)(?:\|raw)?\s*\}\}|\{\$(\w+(?:->\w+)*)(?:\|raw)?\}")


def ler_modelo(html: str) -> list[Any]:
    """Nós do modelo, com `{$nome}` e `{{a->b}}` já no formato `{{a.b}}` do contrato."""
    html = _CITACAO.sub(lambda m: f"{{{{{(m[1] or m[2]).replace('->', '.')}}}}}", html)
    return ler_html(html)


def ler_html(html: str) -> list[Any]:
    leitor = _Leitor()
    leitor.feed(html)
    leitor.close()
    return leitor.terminar()


class _Leitor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._raiz: list[Any] = []
        # (nome, lista de filhos). Seção tem o nome entre colchetes
        self._pilha: list[tuple[str, list[Any]]] = [("", self._raiz)]
        self._sumindo: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self._sumindo:
            if tag == self._sumindo[-1]:
                self._sumindo.append(tag)
            return
        if tag in _SOMEM:
            self._sumindo.append(tag)
            return
        while self._pilha[-1][0] in _FECHA.get(tag, ()):
            self._pilha.pop()
        pai = self._pilha[-1][1]
        if tag not in TAGS:
            self._pilha.append((tag, pai))  # o conteúdo vai direto para o pai
            return
        recebidos = {nome: valor or "" for nome, valor in attrs}
        no: No = {"type": "TElement", "props": {"tag": tag, "attributes": atributos_permitidos(recebidos)}}
        if recebidos.get("id") and "{" not in recebidos["id"]:
            no["id"] = recebidos["id"]
        pai.append(no)
        if tag not in VAZIAS:
            no["children"] = []
            self._pilha.append((tag, no["children"]))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag not in VAZIAS:
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if self._sumindo:
            if tag == self._sumindo[-1]:
                self._sumindo.pop()
            return
        for indice in range(len(self._pilha) - 1, 0, -1):
            nome = self._pilha[indice][0]
            if nome == tag:
                del self._pilha[indice:]
                return
            if nome.startswith("["):
                return  # marca que fecha aqui e abriu fora da seção

    def handle_data(self, data: str) -> None:
        if not self._sumindo:
            self._pilha[-1][1].append(data)

    def handle_comment(self, data: str) -> None:
        achado = _SECAO.fullmatch(data.strip())
        if not achado or self._sumindo:
            return
        nome = achado[2].strip()
        if not achado[1]:
            no: No = {"type": "TSection", "props": {"name": nome}, "children": []}
            self._pilha[-1][1].append(no)
            self._pilha.append((f"[{nome}]", no["children"]))
            return
        while len(self._pilha) > 1 and not self._pilha[-1][0].startswith("["):
            self._pilha.pop()
        if self._pilha[-1][0] != f"[{nome}]":
            raise _aberta(self._pilha[-1][0].strip("[]") or nome)
        self._pilha.pop()

    def terminar(self) -> list[Any]:
        for nome, _ in reversed(self._pilha):
            if nome.startswith("["):
                raise _aberta(nome.strip("[]"))
        return _arrumar(self._raiz, "")


def _aberta(secao: str) -> NucleoError:
    return NucleoError(AdiantiCoreTranslator.translate("The section (^1) was not closed properly", secao))


def atributos_permitidos(recebidos: dict[str, str]) -> dict[str, str]:
    aceitos = {}
    for nome, valor in recebidos.items():
        if nome == "style":
            if estilo := estilo_de_texto(valor):
                aceitos[nome] = estilo
            continue
        if not _ATRIBUTO.fullmatch(nome):
            continue
        # com variável, o endereço só é conhecido depois da troca: quem troca confere
        if nome in ("href", "src") and "{" not in valor and not endereco_seguro(valor, nome == "src"):
            continue
        aceitos[nome] = valor
    return aceitos


# --- espaços -----------------------------------------------------------------------------------------


def _arrumar(filhos: list[Any], pai: str) -> list[Any]:
    """Junta textos vizinhos e tira os espaços que o navegador não mostraria."""
    juntos: list[Any] = []
    for filho in filhos:
        if isinstance(filho, str) and juntos and isinstance(juntos[-1], str):
            juntos[-1] += filho
        else:
            juntos.append(filho)
    saida: list[Any] = []
    for indice, filho in enumerate(juntos):
        if isinstance(filho, str):
            if pai != "pre":
                antes = _borda(juntos[indice - 1]) if indice else _borda_do_pai(pai)
                depois = _borda(juntos[indice + 1]) if indice + 1 < len(juntos) else _borda_do_pai(pai)
                filho = _aparar(filho, antes, depois)
            if filho and not (pai in _ESTRUTURA and filho.isspace()):
                saida.append(filho)
            continue
        nome = "[" if filho["type"] == "TSection" else filho["props"]["tag"]
        if "children" in filho:
            filho["children"] = _arrumar(filho["children"], nome)
            if not filho["children"]:
                del filho["children"]
        saida.append(filho)
    return saida


def _borda(vizinho: Any) -> str:
    if vizinho["type"] == "TSection":
        return "secao"
    return "linha" if vizinho["props"]["tag"] in _EM_LINHA else "bloco"


def _borda_do_pai(pai: str) -> str:
    return "secao" if pai == "[" else "linha" if pai in _EM_LINHA else "bloco"


def _aparar(texto: str, antes: str, depois: str) -> str:
    """Ao lado de bloco o espaço some. Ao lado de seção, só some se tiver quebra de linha."""
    espaco = " \t\r\n\f"
    inicio = texto[: len(texto) - len(texto.lstrip(espaco))]
    if antes == "bloco" or (antes == "secao" and "\n" in inicio):
        texto = texto.lstrip(espaco)
    fim = texto[len(texto.rstrip(espaco)) :]
    if depois == "bloco" or (depois == "secao" and "\n" in fim):
        texto = texto.rstrip(espaco)
    return re.sub(rf"[{espaco}]+", " ", texto)
