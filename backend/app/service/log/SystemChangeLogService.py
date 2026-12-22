"""Grava as diferenças entre dois estados de um registro.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from app.model.apoio import transacao
from app.model.log.rastro import rastro_atual
from app.model.log.SystemChangeLog import SystemChangeLog
from nucleo.core.contexto import requisicao_atual
from nucleo.core.relogio import agora
from nucleo.database import TTransaction
from nucleo.database.tsql_statement import literal_para_log
from nucleo.registry import TSession
from nucleo.util.std_class import to_text


class SystemChangeLogService:
    @classmethod
    def register(
        cls,
        active_record: Any,
        last_state: Mapping[str, Any] | None,
        current_state: Mapping[str, Any],
        operation: str | None = None,
    ) -> None:
        """Uma linha por coluna. Senha e token entram como alterados, sem o valor."""
        antes = last_state or {}
        ignoradas = {
            active_record.get_created_at_column(),
            active_record.get_updated_at_column(),
            active_record.get_deleted_at_column(),
        }
        mudancas = [
            (coluna, *mudanca)
            for coluna in dict.fromkeys((*antes, *current_state))
            if coluna not in ignoradas
            and (mudanca := cls._comparar(coluna, antes, current_state, operation == "delete"))
        ]
        if not mudancas:
            return
        momento = agora()
        requisicao = requisicao_atual()
        chave = active_record.get_primary_key()
        comum = {
            "tablename": active_record.get_entity(),
            "logdate": momento.strftime("%Y-%m-%d %H:%M:%S"),
            "log_year": momento.strftime("%Y"),
            "log_month": momento.strftime("%m"),
            "log_day": momento.strftime("%d"),
            "login": TSession.get_value("login"),
            "primarykey": chave,
            "pkvalue": to_text(antes.get(chave) or current_state.get(chave)),
            "transaction_id": TTransaction.get_uniq_id(),
            "log_trace": rastro_atual(),
            "class_name": requisicao.params.get("class"),
            "php_sapi": "web" if requisicao.http_method else "cli",
        }
        with transacao("log"):
            for coluna, operacao, antigo, novo in mudancas:
                if literal_para_log(coluna, "x") != "'x'":  # mesma regra do log de SQL do Núcleo
                    antigo, novo = (valor and "[REDACTED]" for valor in (antigo, novo))
                SystemChangeLog.create(
                    {
                        **comum,
                        "operation": operacao,
                        "columnname": coluna,
                        "oldvalue": antigo,
                        "newvalue": novo,
                    }
                )

    @staticmethod
    def _comparar(
        coluna: str, antes: Mapping[str, Any], depois: Mapping[str, Any], apagando: bool
    ) -> tuple[str, str, str] | None:
        antigo, novo = to_text(antes.get(coluna)), to_text(depois.get(coluna))
        if apagando:
            return ("deleted", antigo, "") if antigo else None
        if coluna not in depois or antigo == novo:
            return None
        return ("changed" if antigo else "created", antigo, novo)
