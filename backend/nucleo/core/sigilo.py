"""Que nomes guardam segredo. Uma lista só, para o log de SQL, o de alterações e o de requisições."""

from __future__ import annotations

import re

_EM_QUALQUER_LUGAR = (
    r"pass|senha|pwd|secret|segredo|token|jwt|api_?key|signed|csrf|two_factor|otp|recovery|credential|cvv"
    r"|cookie|cartao|private|privad[ao]|webhook|hash(?!tag)|connection_?string"
)
# palavra inteira: "pin" está em "shipping", "auth" em "author" e "key" em "primarykey"
_PALAVRA = (
    r"(?:^|[^a-z])(?:pin|card|auth|authorization|code|codigo|current|key|chave|api|salt|seed|dsn)s?"
    r"(?:$|[^a-z])"
)
_SECRETO = re.compile(f"{_EM_QUALQUER_LUGAR}|{_PALAVRA}", re.IGNORECASE)
_NOVA_PALAVRA = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")


def nome_secreto(nome: str) -> bool:
    """Pelo padrão do nome, e não por uma lista de colunas: vale para tabela que ainda não existe.

    Na dúvida, esconde. `senha_nova`, `cardNumber`, `rest_key` e `codigo` são; `shipping`, `author` e
    `primarykey` não.
    """
    return _SECRETO.search(_NOVA_PALAVRA.sub("_", nome).replace("ã", "a").replace("ó", "o")) is not None
