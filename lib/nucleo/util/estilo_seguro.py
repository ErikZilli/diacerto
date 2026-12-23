"""O estilo que uma pessoa pode pôr no texto dela. As mesmas regras do cliente (estilo.ts).

Só letra, cor e alinhamento, com valor conferido. Posição, tamanho de caixa e `url()` ficam de fora: com
eles, um texto cobriria a tela com um formulário falso ou contaria a outro site quem leu.
"""

from __future__ import annotations

import re
from typing import Any

_COR = re.compile(
    r"#[\da-f]{3,8}|[a-z]{3,20}|rgba?\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}\s*(,\s*[\d.]{1,6}\s*)?\)"
)
_REGRAS = {
    "color": _COR,
    "background-color": _COR,
    "font-family": re.compile(r"[a-z\d '\-]{1,40}(,[a-z\d '\-]{1,40}){0,5}"),
    "font-size": re.compile(r"(\d{1,3}(?:\.\d{1,3})?)(px|pt)"),
    "line-height": re.compile(r"[123](\.\d{1,2})?"),
    "text-align": re.compile(r"left|center|right|justify"),
}
_TAMANHO = 500


def estilo_de_texto(valor: Any) -> str | None:
    """As declarações aceitas, ou None. Letra de 8 a 200 px: menor que isso seria texto escondido."""
    texto = str(valor or "")
    if len(texto) > _TAMANHO:
        return None
    aceitas = {}
    for declaracao in texto.split(";"):
        nome, _, conteudo = declaracao.partition(":")
        nome, conteudo = nome.strip().lower(), conteudo.strip().replace('"', "'")
        regra = _REGRAS.get(nome)
        achado = regra.fullmatch(conteudo.lower()) if regra else None
        if achado is None:
            continue
        if nome == "font-size" and not 8 <= float(achado[1]) * (4 / 3 if achado[2] == "pt" else 1) <= 200:
            continue
        aceitas[nome] = conteudo
    return "; ".join(f"{nome}: {conteudo}" for nome, conteudo in aceitas.items()) or None
