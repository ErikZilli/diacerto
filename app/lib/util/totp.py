"""Código de seis dígitos que muda a cada 30 segundos (TOTP, RFC 6238)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import struct
from urllib.parse import quote, urlencode

PASSO = 30
_DIGITOS = 6


def novo_segredo() -> str:
    """160 bits em base32, como os aplicativos autenticadores esperam."""
    return base64.b32encode(secrets.token_bytes(20)).decode()


def codigo(segredo: str, passo: int) -> str:
    chave = base64.b32decode(segredo + "=" * (-len(segredo) % 8), casefold=True)
    resumo = hmac.digest(chave, struct.pack(">Q", passo), hashlib.sha1)
    inicio = resumo[-1] & 15
    numero = int.from_bytes(resumo[inicio : inicio + 4]) & 0x7FFFFFFF
    return str(numero % 10**_DIGITOS).zfill(_DIGITOS)


def passo_do_codigo(segredo: str, digitado: str, momento: float) -> int | None:
    """Passo em que o código vale, ou None. Aceita um passo antes e um depois, por causa do relógio."""
    digitado = "".join(str(digitado).split())
    atual = int(momento) // PASSO
    achado = None
    for passo in (atual - 1, atual, atual + 1):
        if hmac.compare_digest(codigo(segredo, passo).encode(), digitado.encode()):
            achado = passo
    return achado


def endereco(segredo: str, conta: str, emissor: str) -> str:
    """Conteúdo do QR code."""
    dados = urlencode(
        {"secret": segredo, "issuer": emissor, "digits": _DIGITOS, "period": PASSO}, quote_via=quote
    )
    return f"otpauth://totp/{quote(emissor, safe='')}:{quote(conta, safe='')}?{dados}"
