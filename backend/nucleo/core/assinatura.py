"""Parâmetro assinado: o navegador leva e traz, mas não consegue mudar (`params.signed` do contrato).

O conteúdo não é secreto, só protegido contra troca. Vale para uma classe, um método e um campo, por um
prazo, e só para a sessão que o recebeu: sair, entrar de novo ou trocar de unidade acaba com ele. Guarda
também a página de origem, e quem perde a permissão dela perde junto o que ela assinou.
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
from nucleo.core.contexto import requisicao_atual
from nucleo.core.excecoes import NucleoError, PermissaoNegadaError

_log = logging.getLogger("nucleo.engine")
TELA_VENCIDA = "This screen has expired. Reload the page"
DUAS_HORAS = 2 * 3600
_chave_temporaria = secrets.token_bytes(32)


def _chave() -> bytes:
    """`seed` da seção general. Sem ela só roda em modo debug, com uma chave que muda a cada partida."""
    chave = str(AdiantiApplicationConfig.get().get("general", {}).get("seed") or "")
    if len(chave) >= 32:
        return chave.encode()
    if chave or not AdiantiApplicationConfig.is_debug():
        raise NucleoError("Defina general.seed com pelo menos 32 caracteres")
    return _chave_temporaria


def _portador(criar: bool = False) -> list[Any]:
    """Login, unidade e um código sorteado por sessão. Visitante também tem o seu."""
    from nucleo.registry.tsession import TSession

    codigo = TSession.get_value("assinatura_da_sessao")
    if not codigo and criar:
        codigo = secrets.token_urlsafe(16)
        TSession.set_value("assinatura_da_sessao", codigo)
    return [TSession.get_value("login"), TSession.get_value("userunitid"), codigo]


def _hmac(corpo: bytes) -> bytes:
    return hmac.digest(_chave(), corpo, hashlib.sha256)


def assinar(
    dados: dict[str, Any], classe: str, metodo: str = "", campo: str = "", validade: int = DUAS_HORAS
) -> str:
    """`validade` em segundos. Aceita TCriteria e TFilter dentro de `dados`."""
    from nucleo.registry.codec import codificar

    pagina = str(requisicao_atual().params.get("class") or "")
    vence = int(time.time()) + validade
    corpo = codificar([classe, metodo, campo, _portador(criar=True), pagina, vence, dados]).encode()
    return ".".join(base64.urlsafe_b64encode(p).decode().rstrip("=") for p in (corpo, _hmac(corpo)))


def abrir(assinado: Any, classe: str, metodo: str = "", campo: str = "") -> dict[str, Any]:
    """Devolve os dados ou lança PermissaoNegadaError. O conteúdo só é lido depois de conferido."""
    from nucleo.core.adianti_core_application import AdiantiCoreApplication
    from nucleo.registry.codec import decodificar

    try:
        corpo, assinatura = (
            base64.urlsafe_b64decode(parte + "=" * (-len(parte) % 4)) for parte in str(assinado).split(".")
        )
    except ValueError:
        corpo, assinatura = b"", b""
    if corpo and hmac.compare_digest(assinatura, _hmac(corpo)):
        *escopo, portador, pagina, vence, dados = decodificar(corpo.decode())
        if escopo == [classe, metodo, campo]:
            if not portador[-1] or portador != _portador() or time.time() > vence:
                raise PermissaoNegadaError(AdiantiCoreTranslator.translate(TELA_VENCIDA))
            # sem página: assinado fora de uma requisição, por código do servidor
            if not pagina or AdiantiCoreApplication.pode_executar(pagina):
                return dados
    _log.warning("Parâmetro assinado recusado em %s.%s", classe, metodo)
    raise PermissaoNegadaError(AdiantiCoreTranslator.translate("Permission denied"))
