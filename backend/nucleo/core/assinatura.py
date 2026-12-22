"""Parâmetro assinado: o navegador leva e traz, mas não consegue mudar (`params.signed` do contrato).

O conteúdo não é secreto, só protegido contra troca. Vale para uma classe, um método e um campo, e só
para o usuário que o recebeu.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import logging
import secrets
import time
from typing import Any

from nucleo.core.adianti_application_config import AdiantiApplicationConfig
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError, PermissaoNegadaError

_log = logging.getLogger("nucleo.engine")
_chave_temporaria = secrets.token_bytes(32)


def _chave() -> bytes:
    """`seed` da seção general. Sem ela só roda em modo debug, com uma chave que muda a cada partida."""
    chave = str(AdiantiApplicationConfig.get().get("general", {}).get("seed") or "")
    if len(chave) >= 32:
        return chave.encode()
    if chave or not AdiantiApplicationConfig.is_debug():
        raise NucleoError("Defina general.seed com pelo menos 32 caracteres")
    return _chave_temporaria


def _usuario() -> Any:
    from nucleo.registry.tsession import TSession

    return TSession.get_value("login")


def _hmac(corpo: bytes) -> bytes:
    return hmac.digest(_chave(), corpo, hashlib.sha256)


def assinar(
    dados: dict[str, Any], classe: str, metodo: str = "", campo: str = "", validade: int | None = None
) -> str:
    """`validade` em segundos. Aceita TCriteria e TFilter dentro de `dados`."""
    from nucleo.registry.codec import codificar

    vence = int(time.time()) + validade if validade else None
    corpo = codificar([classe, metodo, campo, _usuario(), vence, dados]).encode()
    return ".".join(base64.urlsafe_b64encode(p).decode().rstrip("=") for p in (corpo, _hmac(corpo)))


def abrir(assinado: Any, classe: str, metodo: str = "", campo: str = "") -> dict[str, Any]:
    """Devolve os dados ou lança PermissaoNegadaError. O conteúdo só é lido depois de conferido."""
    from nucleo.registry.codec import decodificar

    try:
        corpo, assinatura = (
            base64.urlsafe_b64decode(parte + "=" * (-len(parte) % 4)) for parte in str(assinado).split(".")
        )
    except ValueError:
        corpo, assinatura = b"", b""
    if corpo and hmac.compare_digest(assinatura, _hmac(corpo)):
        *escopo, vence, dados = decodificar(corpo.decode())
        if escopo == [classe, metodo, campo, _usuario()] and (vence is None or time.time() <= vence):
            return dados
    _log.warning("Parâmetro assinado recusado em %s.%s", classe, metodo)
    raise PermissaoNegadaError(AdiantiCoreTranslator.translate("Permission denied"))
