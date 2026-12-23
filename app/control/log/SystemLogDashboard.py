"""Painel dos logs: o dia de hoje e o mês, por dia.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.paineis import barras, grade, numero
from app.lib.util.ApplicationTranslator import _t
from app.model.log.SystemAccessLog import SystemAccessLog
from app.model.log.SystemRequestLog import SystemRequestLog
from app.model.log.SystemSqlLog import SystemSqlLog
from nucleo.control import TPage
from nucleo.core.relogio import agora
from nucleo.database import TRepository, TTransaction
from nucleo.widget.container import TPanelGroup, TTable


class SystemLogDashboard(TPage):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title(_t("Dashboard"))
        hoje = agora()
        dia = f"{hoje.day:02}"
        dias = [f"{d:02}" for d in range(1, hoje.day + 1)]
        with TTransaction.open("log"):
            acessos = _por_dia(SystemAccessLog, "login")
            pedidos = _por_dia(SystemRequestLog, "log")
            tempos = _por_dia(SystemRequestLog, "log", "avg", "request_duration")
            comandos = _por_dia(SystemSqlLog, "log")
            paginas = _mais_lentos(["class_name"])
            metodos = _mais_lentos(["class_name", "class_method"])
        self.add(
            grade(
                [
                    numero(_t("Accesses today"), acessos.get(dia, 0), "fas:sign-in-alt", "#00a65a"),
                    numero(_t("Requests today"), pedidos.get(dia, 0), "fas:globe", "#605ca8"),
                    numero(_tempo(), tempos.get(dia, 0), "fas:hourglass-end", "#ff851b", 2),
                    numero(_t("SQL DML Statements"), comandos.get(dia, 0), "fas:database", "#0073b7"),
                ],
                [
                    barras(_t("Accesses by day"), dias, _t("Count"), [acessos.get(d, 0) for d in dias]),
                    barras(_t("Requests by day"), dias, _t("Count"), [pedidos.get(d, 0) for d in dias]),
                ],
                [
                    barras(_tempo(), dias, _t("Average"), [tempos.get(d, 0) for d in dias], 2),
                    barras(
                        _t("SQL statements by day"), dias, _t("Count"), [comandos.get(d, 0) for d in dias]
                    ),
                ],
                [_quadro(_t("Slower pages"), paginas), _quadro(_t("Slower methods"), metodos)],
            )
        )


def _tempo() -> str:
    return f"{_t('Request time average')} (ms)"


def _do_mes(modelo: Any, prefixo: str) -> TRepository:
    hoje = agora()
    consulta = TRepository(modelo)
    return consulta.where(f"{prefixo}_year", "=", f"{hoje.year}").where(
        f"{prefixo}_month", "=", f"{hoje.month:02}"
    )


def _por_dia(modelo: Any, prefixo: str, conta: str = "count", coluna: str = "id") -> dict[str, float]:
    linhas = _do_mes(modelo, prefixo).group_by(f"{prefixo}_day").aggregate(conta, coluna, "total") or []
    return {
        str(getattr(linha, f"{prefixo}_day")).zfill(2): round(float(linha.total or 0), 2) for linha in linhas
    }


def _mais_lentos(grupo: list[str]) -> list[dict[str, Any]]:
    consulta = _do_mes(SystemRequestLog, "log").group_by(grupo).order_by("media", "desc").take(10)
    linhas = consulta.sum_by_and("request_duration", "total").avg_by("request_duration", "media") or []
    titulos = {"class_name": _t("Program"), "class_method": _t("Method")}
    return [
        {
            **{titulos[coluna]: getattr(linha, coluna) for coluna in grupo},
            f"{_t('Average')} (ms)": f"{float(linha.media or 0):.2f}".replace(".", ","),
            "Total (ms)": int(linha.total or 0),
        }
        for linha in linhas
    ]


def _quadro(titulo: str, linhas: list[dict[str, Any]]) -> TPanelGroup:
    vazio = _t("No records found")
    return TPanelGroup.pack(titulo, TTable.from_data(linhas, {"width": "100%"}) if linhas else vazio)
