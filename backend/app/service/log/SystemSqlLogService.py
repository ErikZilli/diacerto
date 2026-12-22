"""Grava cada INSERT, UPDATE e DELETE. Liga por banco, com `slog = "SystemSqlLogService"` no TOML dele.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import re

from app.model.apoio import transacao
from app.model.log.rastro import rastro_atual
from app.model.log.SystemSqlLog import SystemSqlLog
from app.service.log.acesso import origem, quando, quem
from nucleo.core.contexto import requisicao_atual
from nucleo.database import TTransaction
from nucleo.log import AdiantiLoggerInterface

# o que se escreve em um e-mail é de quem recebe
_EMAIL = re.compile(r"\s*(?:INSERT\s+INTO|UPDATE)\s+\W?system_mail_outbox\b", re.IGNORECASE)


class SystemSqlLogService(AdiantiLoggerInterface):
    def write(self, message: str) -> None:
        """O Núcleo já manda o comando sem senha nem token."""
        banco, transacao_atual = TTransaction.get_database(), TTransaction.get_uniq_id()
        tipo = message.lstrip()[:6].upper()
        if banco == "log" or tipo not in ("INSERT", "UPDATE", "DELETE"):
            return
        if email := _EMAIL.match(message):
            message = f"{email[0].strip()} [REDACTED]"
        requisicao = requisicao_atual()
        dados = {
            **quem(),
            **quando(),
            "database_name": banco,
            "sql_command": message,
            "statement_type": tipo,
            "transaction_id": transacao_atual,
            "log_trace": rastro_atual(),
            "class_name": requisicao.params.get("class"),
            "php_sapi": origem(),
            "request_id": requisicao.request_id,
        }
        with transacao("log"):
            SystemSqlLog.create(dados)
