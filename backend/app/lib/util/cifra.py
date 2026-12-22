"""Segredo guardado no banco: cifrado com AES-256-GCM, com chave tirada do `general.seed`.

O texto cifrado fica preso ao uso e ao dono (`contexto`): copiado para outra linha, não abre. Trocar o seed
torna ilegível o que já foi gravado.
"""

from __future__ import annotations

import base64
import binascii
import logging
import secrets

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.hashes import SHA256
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from nucleo.core import AdiantiApplicationConfig
from nucleo.core.excecoes import NucleoError

_VERSAO = "v1:"
_NONCE = 12
_log = logging.getLogger("app.cifra")


def _aes() -> AESGCM:
    """Sempre exige o seed: com a chave provisória do modo debug, nada abriria depois de reiniciar."""
    seed = str(AdiantiApplicationConfig.get().get("general", {}).get("seed") or "")
    if len(seed) < 32:
        raise NucleoError("Defina general.seed (DIACERTO_SEED) com pelo menos 32 caracteres")
    return AESGCM(HKDF(SHA256(), 32, salt=None, info=b"app.lib.util.cifra v1").derive(seed.encode()))


def cifrar(texto: str, contexto: str) -> str:
    nonce = secrets.token_bytes(_NONCE)
    cifrado = nonce + _aes().encrypt(nonce, texto.encode(), contexto.encode())
    return _VERSAO + base64.b64encode(cifrado).decode()


def esta_cifrado(valor: str) -> bool:
    return valor.startswith(_VERSAO)


def decifrar(valor: str, contexto: str) -> str:
    aes = _aes()
    try:
        if not esta_cifrado(valor):
            raise ValueError
        dados = base64.b64decode(valor[len(_VERSAO) :], validate=True)
        return aes.decrypt(dados[:_NONCE], dados[_NONCE:], contexto.encode()).decode()
    except (InvalidTag, ValueError, binascii.Error):
        _log.error("Segredo ilegível em %s: seed trocado, valor mexido ou banco sem migrar", contexto)
        raise NucleoError("Não foi possível ler um dado protegido. Fale com o administrador") from None
