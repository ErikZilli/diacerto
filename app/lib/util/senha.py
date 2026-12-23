"""Senhas: hash com scrypt, conferência e geração."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import string

# 16 MB de memória por conferência, em cinco passadas (recomendação da OWASP para scrypt)
_N, _R, _P = 2**14, 8, 5
_PREFIXO = f"$scrypt${_N}${_R}${_P}$"
_SIMBOLOS = "!@#$%*-+?"
# as contas admin / admin e user / user, com que o sistema nasce, como na origem
SENHAS_PADRAO = ("admin", "user")
_LETRAS = "".join(c for c in string.ascii_letters + string.digits if c not in "0O1lI")


def _derivar(senha: str, sal: bytes, n: int, r: int, p: int) -> bytes:
    return hashlib.scrypt(senha.encode(), salt=sal, n=n, r=r, p=p, dklen=32)


def gerar_hash(senha: str) -> str:
    sal = secrets.token_bytes(16)
    partes = (base64.b64encode(parte).decode() for parte in (sal, _derivar(senha, sal, _N, _R, _P)))
    return _PREFIXO + "$".join(partes)


def conferir(senha: str, guardado: str | None) -> bool:
    """Sem hash guardado faz a mesma conta e recusa, para o tempo não dizer se o login existe."""
    try:
        _, nome, n, r, p, sal, esperado = str(guardado or "").split("$")
        if nome != "scrypt":
            raise ValueError(nome)
        calculado = _derivar(senha, base64.b64decode(sal), int(n), int(r), int(p))
        return hmac.compare_digest(calculado, base64.b64decode(esperado))
    except ValueError:
        _derivar(senha, b"0" * 16, _N, _R, _P)
        return False


def precisa_refazer(guardado: str) -> bool:
    return not guardado.startswith(_PREFIXO)


def senha_aleatoria(tamanho: int = 16) -> str:
    """Passa no TStrongPasswordValidator. Não usa caracteres que se confundem (0 e O, 1 e l)."""
    while True:
        senha = "".join(secrets.choice(_LETRAS + _SIMBOLOS) for _ in range(tamanho))
        tipos = (str.isupper, str.islower, str.isdigit, _SIMBOLOS.__contains__)
        if all(any(tipo(c) for c in senha) for tipo in tipos):
            return senha
