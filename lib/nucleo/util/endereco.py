"""Checagem de cor e de endereço que vão para a tela. As mesmas regras do cliente (url.ts e estilo.ts)."""

from __future__ import annotations

import re
from typing import Any

_COR = re.compile(r"#[\da-fA-F]{3,8}|[A-Za-z]+")
_IMAGEM = re.compile(r"data:image/(png|jpeg|gif|webp);base64,[\w+/=]+", re.IGNORECASE | re.ASCII)
_PROTOCOLO = re.compile(r"([a-z][a-z\d+.-]*):", re.IGNORECASE)
_PERMITIDOS = ("http", "https", "mailto", "tel")


def cor_segura(valor: Any) -> str | None:
    """`#hex` ou nome CSS. Qualquer outro formato é ignorado."""
    texto = str(valor or "").strip()
    return texto if _COR.fullmatch(texto) else None


def endereco_seguro(valor: Any, imagem: bool = False) -> str | None:
    """Endereço relativo ou de protocolo conhecido. `imagem` aceita também imagem embutida, menos SVG."""
    texto = str(valor or "")
    if imagem and _IMAGEM.fullmatch(texto):
        return texto
    # o navegador ignora espaço e controle no meio do protocolo, então a checagem ignora também
    protocolo = _PROTOCOLO.match(re.sub(r"[\x00-\x20]", "", texto))
    return texto if texto and (not protocolo or protocolo[1].lower() in _PERMITIDOS) else None
