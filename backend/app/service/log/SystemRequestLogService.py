"""Registro de cada requisição atendida (`general.request_log`).

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import json
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit

from app.model.apoio import transacao
from app.model.log.SystemRequestLog import SystemRequestLog
from app.service.log.acesso import quando, quem
from nucleo.core.adianti_application_loader import AdiantiApplicationLoader
from nucleo.core.contexto import requisicao_atual
from nucleo.core.json_contrato import para_json
from nucleo.core.permissao import classe_publica
from nucleo.core.sigilo import nome_secreto

_OCULTO = "*****"
_ROTA = ("class", "method", "static")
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
        # antes de entrar, a pessoa erra de campo e digita a senha no login: ficam só os nomes
        # nas telas de Comunicação, o que se escreve é de quem recebe
        classe = str(requisicao.params.get("class") or "")
        so_nomes = classe_publica(classe) or _de_comunicacao(classe)
        consulta = _limpar_consulta(requisicao.query_string, so_nomes)
        parametros = para_json(requisicao.params)
        corpo = json.dumps(_so_nomes(parametros) if so_nomes else _limpar(parametros), ensure_ascii=False)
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
                    "response_status": requisicao.status if web else None,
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
    # `key` com um número é o registro que a tela abriu
    if valor and nome_secreto(nome) and not (nome == "key" and str(valor).isdecimal()):
        return _OCULTO
    if isinstance(valor, dict):
        return {chave: _limpar(item, str(chave)) for chave, item in valor.items()}
    if isinstance(valor, list):
        return [_limpar(item) for item in valor]
    if isinstance(valor, str) and valor.lstrip()[:1] in ("{", "["):  # JSON dentro de texto
        try:
            dentro = json.loads(valor)
        except (ValueError, RecursionError):
            return valor
        return json.dumps(_limpar(dentro), ensure_ascii=False)
    return valor


def _de_comunicacao(classe: str) -> bool:
    if classe == "SystemSupportForm":  # está nas telas de administração, mas também leva um texto a alguém
        return True
    tela = AdiantiApplicationLoader.autoload(classe)
    return tela is not None and ".control.communication." in f".{tela.__module__}."


def _fica(nome: str, valor: Any) -> bool:
    """A rota e o código do registro que a tela abriu."""
    return nome in _ROTA or (nome in ("id", "key") and str(valor).isdecimal())


def _so_nomes(valores: dict[str, Any]) -> dict[str, Any]:
    return {nome: valor if _fica(nome, valor) else _OCULTO for nome, valor in valores.items()}


def _limpar_consulta(consulta: str, so_nomes: bool) -> str:
    pares = parse_qsl(consulta, keep_blank_values=True)
    if so_nomes:
        pares = [(nome, valor if _fica(nome, valor) else _OCULTO) for nome, valor in pares]
    return urlencode([(nome, _limpar(valor, nome)) for nome, valor in pares], safe="*")
