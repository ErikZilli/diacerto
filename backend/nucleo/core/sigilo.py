"""Que nomes guardam segredo. Uma lista só, para o log de SQL, o de alterações e o de requisições."""

from __future__ import annotations

import re

_EM_QUALQUER_LUGAR = (
    r"pass|senha|pwd|secret|segredo|token|jwt|api_?key|signed|csrf|two_factor|otp|recovery|credential|cvv"
    r"|cookie|cartao"
)
# palavra inteira: "pin" está em "shipping" e "auth" em "author"
_PALAVRA = r"(?:^|[^a-z])(?:pin|card|auth|authorization|code|codigo|current)(?:$|[^a-z])"
_SECRETO = re.compile(f"{_EM_QUALQUER_LUGAR}|{_PALAVRA}", re.IGNORECASE)
_NOVA_PALAVRA = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")


def nome_secreto(nome: str) -> bool:
    """`senha_nova`, `cardNumber` e `codigo` são; `shipping` e `author` não."""
    return _SECRETO.search(_NOVA_PALAVRA.sub("_", nome).replace("ã", "a").replace("ó", "o")) is not None
