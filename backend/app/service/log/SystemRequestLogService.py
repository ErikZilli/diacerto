"""Registro de cada requisição atendida (`general.request_log`).

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import json
import re
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit

from app.model.apoio import transacao
from app.model.log.SystemRequestLog import SystemRequestLog
from app.service.log.acesso import quando, quem
from nucleo.core.contexto import requisicao_atual
from nucleo.core.json_contrato import para_json

_SECRETO = re.compile(
    r"pass|senha|secret|token|jwt|api_?key|signed|csrf|two_factor|otp|recovery|credential|^(code|codigo)$",
    re.IGNORECASE,
)
_OCULTO = "*****"
# Lista do que entra, e não do que sai: cookie e authorization nunca vão para o log
_CABECALHOS = (
    "User-Agent",
    "Accept-Language",
    "Content-Type",
    "Content-Length",
    "Origin",
    "X-Requested-With",
)
_CORPO_MAXIMO = 20_000


class SystemRequestLogService:
    @staticmethod
    def register(endpoint: str | None = None, duration: float | None = None) -> str:
        """Grava a requisição atual e devolve o código dela. `duration` em segundos."""
        requisicao = requisicao_atual()
        endereco = urlsplit(requisicao.url)
        web = bool(requisicao.http_method)
        consulta = _limpar_consulta(requisicao.query_string)
        corpo = json.dumps(_limpar(para_json(requisicao.params)), ensure_ascii=False)
        cabecalhos = {nome: requisicao.headers[nome] for nome in _CABECALHOS if nome in requisicao.headers}
        with transacao("log"):
            registro = SystemRequestLog.create(
                {
                    **quem(),
                    **quando(),
                    "endpoint": endpoint,
                    "class_name": str(requisicao.params.get("class") or "")[:256],
                    "class_method": str(requisicao.params.get("method") or "")[:256],
                    "http_host": (endereco.hostname or "")[:256] if web else "cli",
                    "server_port": str(_porta(endereco) or "") if web else "",
                    "request_uri": f"{endereco.path}?{consulta}" if web else "app.cmd",
                    "request_method": requisicao.http_method or "CLI",
                    "query_string": consulta,
                    "request_headers": json.dumps(cabecalhos, ensure_ascii=False) if web else None,
                    "request_body": corpo[:_CORPO_MAXIMO],
                    "request_duration": int((duration or 0) * 1000),
                }
            )
        return str(registro.id)


def _porta(endereco: Any) -> int | None:
    try:
        return endereco.port
    except ValueError:  # Host inventado por quem chamou
        return None


def _limpar(valor: Any, nome: str = "") -> Any:
    """Troca por asteriscos tudo que tem nome de segredo, em qualquer nível."""
    if valor and _SECRETO.search(nome):
        return _OCULTO
    if isinstance(valor, dict):
        return {chave: _limpar(item, str(chave)) for chave, item in valor.items()}
    if isinstance(valor, list):
        return [_limpar(item) for item in valor]
    return valor


def _limpar_consulta(consulta: str) -> str:
    pares = parse_qsl(consulta, keep_blank_values=True)
    return urlencode([(nome, _limpar(valor, nome)) for nome, valor in pares], safe="*")
