"""Limpa HTML digitado por pessoa antes de gravar. As mesmas regras do cliente (html.ts)."""

from __future__ import annotations

import re
from html import escape, unescape
from typing import Any
from urllib.parse import urlsplit

import nh3

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.util.endereco import endereco_seguro
from nucleo.util.estilo_seguro import estilo_de_texto

_TAGS = set(
    "a b blockquote br code div em h1 h2 h3 h4 hr i img li ol p pre s span strike strong sub sup table "
    "tbody td th thead tr u ul".split()
)
_ATRIBUTOS = {"*": {"title", "align", "colspan", "rowspan", "style"}, "a": {"href"}, "img": {"src", "alt"}}

FUNDO = 100  # marcas uma dentro da outra. Quem monta a página desce uma por uma, e muitas derrubam o pedido
# Daqui para cima, só o texto. O tempo da limpeza cresce com o quadrado do fundo e da quantidade de `&`
MARCAS = 10_000
ECOMERCIAL = 100_000
TAMANHO = 1_000_000  # caracteres que entram. O editor recusa antes, com aviso
SAIDA = 2_000_000
REPETIDO = 5_000_000  # quanto a formatação aberta pode ser repetida, nas contas de `_repetido`
ATRIBUTOS_POR_MARCA = 100  # o leitor compara cada atributo com os outros da marca: o tempo é o quadrado
ATRIBUTOS = 20_000
_LEITURA = (
    20_000_000  # caracteres lidos ao contar atributos. Só passa quem monta marcas umas dentro das outras
)
_POR_MARCA = 100  # cada marca repetida ocupa memória, por menor que seja o texto dela
# As que o leitor de HTML abre de novo em cada bloco, mesmo as que a limpeza tira depois
_FORMATACAO = frozenset("a b big code em font i nobr s small strike strong tt u".split())
_SEM_FIM = frozenset(
    "area base basefont bgsound br col embed frame hr image img input keygen link meta param source track "
    "wbr".split()
)
# Dentro destas o leitor segue outras regras, e um `</b>` pode não fechar nada
_OUTRAS_REGRAS = frozenset(
    "frameset iframe math noembed noframes noscript plaintext script select style svg template textarea "
    "title xmp".split()
)
_ABRE = re.compile(r"<(?=[a-zA-Z/!?])")
# Só os espaços do HTML. Os quantificadores com `+` no fim não voltam atrás: o tempo segue o tamanho
_EXATA = re.compile(
    r"""<(/?)([a-zA-Z][a-zA-Z\d:-]*+)"""
    r"""(?:[ \t\n\r\f]++[\w:-]++(?:=(?:"[^"<>]*+"|'[^'<>]*+'|[^ \t\n\r\f"'<>=`]++))?+)*+[ \t\n\r\f]*+/?>""",
    re.ASCII,
)
_COMENTARIO = re.compile(r"<!--(?!-?>).*?--!?>|<(?:!(?!--)|\?)[^>]*>", re.DOTALL)
_INICIO = re.compile(r"</?[a-zA-Z][^ \t\n\r\f/>]*+")
# Como o leitor de HTML separa: o nome pode ter quase tudo, e aspas sem fim levam o resto do texto
_UM_ATRIBUTO = re.compile(
    r"""[ \t\n\r\f/]*+[^ \t\n\r\f/>][^ \t\n\r\f/>=]*+"""
    r"""(?:[ \t\n\r\f]*+=[ \t\n\r\f]*+(?:"[^"]*+"?|'[^']*+'?|[^ \t\n\r\f>]*+))?+"""
)
_VAZIAS = frozenset(("br", "hr", "img"))
# o texto e os atributos saem da limpeza com `<` escapado, mas o atributo pode ter `>`
_MARCA = re.compile(r'<(/?)([a-z][a-z\d]*)((?:\s+[\w-]+="[^"]*")*)\s*>')

_ATRIBUTO = re.compile(r'([\w-]+)="([^"]*)"')


def _conferir(tag: str, atributo: str, valor: str) -> str | None:
    if atributo in ("href", "src"):
        return endereco_seguro(valor, imagem=tag == "img")
    if atributo == "style":
        return estilo_de_texto(valor)
    return valor


def limpar_html(valor: Any) -> str:
    """Tira script, evento e tudo o que não está na lista permitida. Do estilo, fica letra, cor e alinhamento.

    As marcas abaixo do limite de fundo também saem, e o texto delas fica.
    Imagem de outro site vira link: carregada sozinha, ela contaria a quem mandou que a pessoa leu, e de onde.
    """
    html = str(valor or "")
    if _pesado(html):
        return _so_o_texto(html)
    limpo = nh3.clean(
        html,
        tags=_TAGS,
        attributes=_ATRIBUTOS,
        attribute_filter=_conferir,
        url_schemes={"http", "https", "mailto", "tel", "data"},
    )
    limpo = _arrumar(limpo)
    return limpo if len(limpo) <= SAIDA else _so_o_texto(html)


def _so_o_texto(html: str) -> str:
    texto = unescape(re.sub(r"<[^<>]*>", " ", html))
    return escape(texto[: SAIDA // 6])  # escapado, um caractere vira no máximo seis


def _pesado(html: str) -> bool:
    return (
        len(html) > TAMANHO
        or html.count("&") > ECOMERCIAL
        or len(re.findall("<[a-zA-Z]", html)) > MARCAS
        or len(re.findall("</[a-zA-Z]", html)) > MARCAS
        or _atributos_demais(html)
        or _repetido(html) > REPETIDO
    )


def _atributos_demais(html: str) -> bool:
    """Conta em todo lugar onde uma marca pode começar, mesmo dentro de comentário ou de aspas.

    Dali em diante só há um jeito de ler, então a conta nunca fica abaixo da que o leitor vai achar.
    """
    total = lidos = 0
    for inicio in _INICIO.finditer(html):
        onde = inicio.end()
        for quantos in range(ATRIBUTOS_POR_MARCA + 1):
            atributo = _UM_ATRIBUTO.match(html, onde)
            if atributo is None:
                break
            onde = atributo.end()
            total += 1
            if quantos == ATRIBUTOS_POR_MARCA:
                return True
        lidos += onde - inicio.start()
        if total > ATRIBUTOS or lidos > _LEITURA:
            return True
    return False


def _repetido(html: str) -> int:
    """No máximo quanto a limpeza vai repetir da formatação aberta, em uma passada só.

    O leitor de HTML abre de novo, em cada bloco, toda formatação que ficou sem fechar: 1.600 `<b>` e 1.600
    parágrafos, em 37 KB, viravam 771 MB. Só desconta o fechamento que com certeza vale: o da última marca
    aberta, sem nada estranho antes (aspas soltas, `<svg>`, comentário sem fim). Na dúvida, conta a mais.
    """
    total = abertas = lido = 0
    pilha: list[tuple[str, int]] = []
    confia = True
    for abre in _ABRE.finditer(html):
        inicio = abre.start()
        if inicio < lido:
            continue  # dentro de um comentário
        if confia and html[inicio + 1] in "!?" and (comentario := _COMENTARIO.match(html, inicio)):
            lido = comentario.end()
            continue
        marca = _EXATA.match(html, inicio)
        nome = marca[2].lower() if marca else ""
        if marca is None:
            confia = False
            fim = html.find("<", inicio + 1)
            abertas += (fim if fim >= 0 else len(html)) - inicio + _POR_MARCA
        elif marca[1]:
            if confia and pilha and pilha[-1][0] == nome:
                abertas -= pilha.pop()[1]
        elif nome not in _SEM_FIM:
            confia = confia and nome not in _OUTRAS_REGRAS
            peso = len(marca[0]) + _POR_MARCA if nome in _FORMATACAO else 0
            abertas += peso
            pilha.append((nome, peso))
        total += abertas
        if total > REPETIDO:
            break
    return total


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
