"""Grava cada INSERT, UPDATE e DELETE. Liga por banco, com `slog = "SystemSqlLogService"` no TOML dele.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import re

from app.model.apoio import transacao
from app.model.communication.particular import tabelas_particulares
from app.model.log.rastro import rastro_atual
from app.model.log.SystemSqlLog import SystemSqlLog
from app.service.log.acesso import origem, quando, quem
from nucleo.core.contexto import requisicao_atual
from nucleo.database import TTransaction
from nucleo.log import AdiantiLoggerInterface

_ALVO = re.compile(r"\s*(INSERT\s+INTO|UPDATE|DELETE\s+FROM)\s+\W?(\w+)", re.IGNORECASE)


def _sem_conteudo(comando: str) -> str:
    """O que se escreve em mensagem, documento, aviso ou e-mail é de quem recebe: ficam o tipo e a tabela.

    Procura o nome da tabela no comando inteiro, para valer também em subconsulta e com o esquema na frente.
    """
    if not tabelas_particulares().intersection(re.findall(r"\w+", comando.lower())):
        return comando
    alvo = _ALVO.match(comando)
    return f"{' '.join(alvo.groups()) if alvo else comando.split()[0]} [REDACTED]"


class SystemSqlLogService(AdiantiLoggerInterface):
    def write(self, message: str) -> None:
        """O Núcleo já manda o comando sem senha nem token."""
        banco, transacao_atual = TTransaction.get_database(), TTransaction.get_uniq_id()
        tipo = message.lstrip()[:6].upper()
        if banco == "log" or tipo not in ("INSERT", "UPDATE", "DELETE"):
            return
        requisicao = requisicao_atual()
        dados = {
            **quem(),
            **quando(),
            "database_name": banco,
            "sql_command": _sem_conteudo(message),
            "statement_type": tipo,
            "transaction_id": transacao_atual,
            "log_trace": rastro_atual(),
            "class_name": requisicao.params.get("class"),
            "php_sapi": origem(),
            "request_id": requisicao.request_id,
        }
        with transacao("log"):
            SystemSqlLog.create(dados)
