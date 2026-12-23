"""Registro de entrada e saída.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections import Counter

from app.model.apoio import onde, transacao
from app.model.log.SystemAccessLog import SystemAccessLog
from app.service.log.acesso import hash_da_sessao, quando, quem
from nucleo.core.relogio import agora, agora_texto
from nucleo.database import TFilter, TRepository


class SystemAccessLogService:
    @staticmethod
    def register_login(impersonated: bool = False, impersonated_by: str | None = None) -> None:
        dados = quem()
        dados["sessionid"] = dados.pop("session_id")
        dados.update(quando("login_time", "login"))
        dados.update(impersonated="Y" if impersonated else "N")
        dados["impersonated_by"] = impersonated_by or dados["impersonated_by"]
        with transacao("log"):
            SystemAccessLog.create(dados)

    @staticmethod
    def register_logout() -> None:
        sessao = hash_da_sessao()
        if sessao is None:
            return
        with transacao("log"):
            registro = onde(SystemAccessLog, sessionid=sessao).order_by("id", "desc").first()
            if registro is not None and not registro.logout_time:
                registro.logout_time = agora_texto()
                registro.store()

    @staticmethod
    def get_stats_by_day() -> dict[str, int]:
        """Entradas do mês atual por dia: `{"01": 3, "05": 1}`."""
        with transacao("log"):
            consulta = TRepository(SystemAccessLog)
            consulta.add_filter(TFilter("login_time", ">=", agora().strftime("%Y-%m-01")))
            consulta.add_filter(TFilter("login_time", "<=", agora().strftime("%Y-%m-31 23:59:59")))
            dias = Counter(str(registro.login_time)[8:10] for registro in consulta.load())
        return dict(sorted(dias.items()))
