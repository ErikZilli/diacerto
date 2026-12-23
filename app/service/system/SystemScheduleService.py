"""Roda as tarefas agendadas do minuto atual. O cron do servidor chama a cada minuto:

* * * * * cd /caminho/do/projeto && .venv/bin/python -m comando "class=SystemScheduleService&method=run"

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from datetime import datetime
from typing import Any

from app.lib.util.ApplicationTranslator import _t
from app.model.apoio import onde
from app.model.communication.schedule.SystemSchedule import SystemSchedule
from app.model.log.SystemScheduleLog import SystemScheduleLog
from app.service.auth.SystemLoginAttemptService import SystemLoginAttemptService
from app.service.auth.SystemRestTokenService import SystemRestTokenService
from nucleo.core import AdiantiApplicationLoader
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.contexto import escopo_requisicao
from nucleo.core.excecoes import NucleoError
from nucleo.core.relogio import agora, agora_texto
from nucleo.database import TTransaction
from nucleo.service import AdiantiJob

_log = logging.getLogger("app.agenda")

CAMPOS_DO_TIPO: dict[str, tuple[str, ...]] = {
    "M": ("monthday", "hour", "minute"),
    "W": ("weekday", "hour", "minute"),
    "D": ("hour", "minute"),
    "H": ("minute",),
    "F": (),
}


class SystemScheduleService(AdiantiJob):
    @classmethod
    def run(cls, request: Mapping[str, Any] | None = None) -> int:
        """Devolve quantas tarefas rodaram. Uma que falha vai para o log e não impede as outras."""
        momento = agora()
        SystemLoginAttemptService.purge()
        SystemRestTokenService.purge()
        with TTransaction.open("communication"):
            ativas = onde(SystemSchedule, active="Y").order_by("id").load()
        rodaram = 0
        for tarefa in ativas:
            if not na_hora(tarefa, momento) or not cls._reservar(tarefa.id, momento):
                continue
            rodaram += 1
            cls._executar_e_registrar(tarefa, dict(request or {}))
        return rodaram

    @classmethod
    def _executar_e_registrar(cls, tarefa: Any, request: dict[str, Any]) -> str | None:
        """Devolve o erro, ou None se a tarefa terminou."""
        erro = cls._executar(tarefa, request)
        with TTransaction.open("log"):
            SystemScheduleLog.create(
                {
                    "logdate": agora_texto(),
                    "title": tarefa.title,
                    "class_name": tarefa.class_name,
                    "method": tarefa["method"],
                    "status": "N" if erro else "Y",
                    "message": erro,
                }
            )
        return erro

    @staticmethod
    def _reservar(id: int, momento: datetime) -> bool:
        """Só um agendador leva cada tarefa em cada minuto."""
        minuto = momento.strftime("%Y-%m-%d %H:%M")
        with TTransaction.open("communication") as conn:
            feito = conn.prepare(
                "UPDATE system_schedule SET last_run = ? WHERE id = ? AND (last_run IS NULL OR last_run <> ?)"
            ).execute([minuto, id, minuto])
        return feito.row_count == 1

    @staticmethod
    def _executar(tarefa: Any, request: dict[str, Any]) -> str | None:
        nome, metodo = str(tarefa.class_name or ""), str(tarefa["method"] or "")
        try:
            classe = AdiantiApplicationLoader.autoload(nome)
            if classe is None or not issubclass(classe, AdiantiJob):
                raise NucleoError(_t("Class ^1 is not a job", nome))
            # estado limpo: sessão e transação esquecidas por uma tarefa não chegam na próxima
            with escopo_requisicao({**request, "class": nome, "method": metodo}):
                AdiantiCoreApplication.execute(nome, metodo, request, "cli")
        except Exception as erro:
            _log.exception("Tarefa agendada %s falhou", nome)
            return str(erro) or type(erro).__name__
        return None


def na_hora(tarefa: Any, momento: datetime) -> bool:
    """Tipos: M (dia do mês), W (dia da semana, 1 é domingo), D (todo dia), H (toda hora), F (a cada cinco
    minutos). Na origem a tarefa de domingo nunca roda: ela procura o dia 8."""
    agora_e = {
        "monthday": momento.day,
        "weekday": momento.isoweekday() % 7 + 1,
        "hour": momento.hour,
        "minute": momento.minute,
    }
    if tarefa.schedule_type == "F":
        return momento.minute % 5 == 0
    campos = CAMPOS_DO_TIPO.get(tarefa.schedule_type, ())
    return bool(campos) and all(_numero(tarefa[campo]) == agora_e[campo] for campo in campos)


def _numero(texto: Any) -> int | None:
    """O PostgreSQL completa char(2) com espaço."""
    texto = str(texto or "").strip()
    return int(texto) if texto.isdecimal() else None
