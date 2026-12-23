"""Que nomes guardam segredo. Uma lista só, para o log de SQL, o de alterações, o de requisições e o Trace.

O React usa as mesmas regras, em `lib/nucleo-react/util/sigilo.json`. Mudou aqui: rode `tests/test_sigilo.py`
com `NUCLEO_GRAVAR_EXEMPLO=1` e depois os testes do React.
"""

from __future__ import annotations

import re
import unicodedata

_EM_QUALQUER_LUGAR = (
    r"pass|senha|pwd|secret|segredo|token|jwt|api_?key|signed|csrf|two_factor|otp|recovery|credential|cvv"
    r"|cookie|cartao|private|privad[ao]|webhook|hash(?!tag)|connection_?string"
    r"|bearer|pfx|certificad[ao]|certificate"
)
# Palavras coladas, como `accesskey` e `chaveapi`: comparadas com o nome sem nenhum separador
_JUNTAS = (
    r"(?:access|api|auth|cipher|client|encryption|license|master|public|rest|service|signing|ssh)"
    r"key(?!board|word)"
    r"|chave(?:acesso|api|assinatura|cripto|mestra|pix|publica|rest)"
    r"|(?:auth|pin|security)code|codigo(?:acesso|seguranca)|cardnumber"
)
# palavra inteira: "pin" está em "shipping", "auth" em "author" e "key" em "primarykey"
_PALAVRA = (
    r"(?:^|[^a-z])(?:pin|card|auth|authorization|code|codigo|current|key|chave|api|salt|seed|dsn)s?"
    r"(?:$|[^a-z])"
)
_SECRETO = re.compile(f"{_EM_QUALQUER_LUGAR}|{_PALAVRA}", re.IGNORECASE)
_COLADO = re.compile(_JUNTAS, re.IGNORECASE)
_NOVA_PALAVRA = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")

# o JavaScript lê estas expressões do mesmo jeito
REGRAS_DO_REACT = {"secreto": _SECRETO.pattern, "colado": _COLADO.pattern}


def nome_secreto(nome: str) -> bool:
    """Pelo padrão do nome, e não por uma lista de colunas: vale para tabela que ainda não existe.

    Na dúvida, esconde. `senha_nova`, `cardNumber`, `rest_key`, `accesskey` e `codigo` são; `shipping`,
    `author` e `primarykey` não.
    """
    nome = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    if _COLADO.search(re.sub(r"[^a-zA-Z]", "", nome)):
        return True
    return _SECRETO.search(_NOVA_PALAVRA.sub("_", nome)) is not None
