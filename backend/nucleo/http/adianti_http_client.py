"""Cliente de APIs que respondem JSON.

Diferença de segurança: o certificado TLS é sempre conferido (a origem desliga a conferência).

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

from nucleo.core.adianti_application_config import AdiantiApplicationConfig
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError


class AdiantiHttpClient:
    @staticmethod
    def request(
        url: str,
        method: str = "POST",
        params: Mapping[str, Any] | None = None,
        authorization: str | None = None,
        headers: Mapping[str, str] | None = None,
        timeout: float = 30,
    ) -> Any:
        """Faz a chamada e devolve o campo `data` da resposta, ou a resposta inteira.

        POST e PUT mandam `params` em JSON; GET e DELETE, no endereço. Resposta com `status: error`,
        `error` ou `errors` vira NucleoError.
        """
        method = method.upper()
        if urlsplit(url).scheme not in ("http", "https"):
            raise NucleoError(AdiantiCoreTranslator.translate("Invalid parameter (^1) in ^2", url, "url"))
        corpo = None
        if method in ("POST", "PUT", "PATCH"):
            corpo = json.dumps(params or {}).encode()
        elif params:
            url += ("&" if "?" in url else "?") + urlencode(params, doseq=True)
        pedido = Request(url, data=corpo, method=method, headers=dict(headers or {}))
        if corpo is not None and not pedido.has_header("Content-type"):
            pedido.add_header("Content-Type", "application/json")
        if authorization:
            # não acompanha redirecionamento, para a chave não ir parar em outro servidor
            pedido.add_unredirected_header("Authorization", authorization)
        try:
            with urlopen(pedido, timeout=timeout) as resposta:
                texto = resposta.read().decode("utf-8", "replace")
        except HTTPError as erro:
            with erro:  # erro HTTP também traz corpo, com a mensagem da API
                texto = erro.read().decode("utf-8", "replace")
        except (URLError, OSError) as erro:
            raise NucleoError(str(getattr(erro, "reason", erro))) from erro
        return _interpretar(texto)


def _interpretar(texto: str) -> Any:
    try:
        retorno = json.loads(texto)
    except ValueError:
        mensagem = AdiantiCoreTranslator.translate("Return is not a valid JSON. Check the URL")
        detalhe = f" {texto}" if AdiantiApplicationConfig.is_debug() else ""
        raise NucleoError(mensagem + detalhe) from None
    if not isinstance(retorno, dict):
        return retorno
    if retorno.get("status") == "error":
        raise NucleoError(str(retorno.get("data") or retorno.get("message") or "error"))
    for chave in ("error", "errors"):
        erro = retorno.get(chave)
        if erro:
            com_mensagem = isinstance(erro, dict) and erro.get("message")
            raise NucleoError(str(erro["message"] if com_mensagem else erro))
    return retorno["data"] if retorno.get("data") is not None else retorno
