"""Grava as diferenças entre dois estados de um registro.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from typing import Any

from app.model.apoio import transacao
from app.model.log.rastro import rastro_atual
from app.model.log.SystemChangeLog import SystemChangeLog
from app.service.log.acesso import origem, quando, quem
from nucleo.core.contexto import requisicao_atual
from nucleo.database import TTransaction
from nucleo.database.tsql_statement import literal_para_log
from nucleo.util.std_class import to_text


class SystemChangeLogService:
    @classmethod
    def register(
        cls,
        active_record: Any,
        last_state: Mapping[str, Any] | None,
        current_state: Mapping[str, Any],
        operation: str | None = None,
        secret_columns: Collection[str] = (),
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
        chave = active_record.get_primary_key()
        comum = {
            "tablename": active_record.get_entity(),
            **quem(),
            **quando(),
            "primarykey": chave,
            "pkvalue": to_text(antes.get(chave) or current_state.get(chave)),
            "transaction_id": TTransaction.get_uniq_id(),
            "log_trace": rastro_atual(),
            "class_name": requisicao_atual().params.get("class"),
            "php_sapi": origem(),
        }
        with transacao("log"):
            for coluna, operacao, antigo, novo in mudancas:
                if (
                    coluna in secret_columns or literal_para_log(coluna, "x") != "'x'"
                ):  # mesma regra do log de SQL do Núcleo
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
