"""Tarefas agendadas.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.communication.schedule.textos import dias_da_semana, tipos
from app.lib.control.lista import ListaDoTemplate, sim_ou_nao
from app.lib.util.ApplicationTranslator import _t
from app.model.apoio import codigo_do_pedido
from app.model.communication.schedule.SystemSchedule import SystemSchedule
from app.service.system.SystemScheduleService import SystemScheduleService
from nucleo.database import TTransaction
from nucleo.widget.base import TElement
from nucleo.widget.dialog import TMessage, TToast
from nucleo.widget.form import TEntry


class SystemScheduleList(ListaDoTemplate):
    _busca_rapida = "title"

    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar("communication", "SystemSchedule", _t("Schedules"))
        self._filtro("Id", TEntry("id"), "=")
        self._filtro(_t("Title"), TEntry("title"))
        self._coluna("id", "Id", "center", 70)
        self._coluna("title", _t("Title"))
        self._coluna("{class_name}::{method}()", _t("Method"), ordena=False, some_em=1000)
        self._coluna(
            "schedule_type", _t("Frequency"), ordena=False, some_em=820, transformador=self._frequencia
        )
        self._coluna("active", _t("Active"), "center", 100, transformador=sim_ou_nao)
        self._editar_e_excluir("SystemScheduleForm")
        self._acao(_t("Activate/Deactivate"), [self, "on_turn_on_off"], "fas:power-off orange", grava=True)
        self._acao(_t("Execute"), [self, "on_execute"], "fas:bolt", grava=True)
        self._montar("SystemScheduleForm")
        aviso = TElement.tag(
            "p", _t("Have the server run this line every minute, or nothing here will start:")
        )
        linha = TElement.tag("code", 'python -m comando "class=SystemScheduleService&method=run"')
        self.add(TElement.tag("div", [aviso, linha], {"class": "nota"}))

    @staticmethod
    def _frequencia(tipo: Any, tarefa: Any) -> str:
        hora = f"{str(tarefa.hour or '').strip()}:{str(tarefa.minute or '').strip()}"
        quando = {
            "M": (str(tarefa.monthday or "").strip(), hora),
            "W": (dias_da_semana().get(str(tarefa.weekday or "").strip(), ""), hora),
            "D": (hora,),
            "H": (_t("minute ^1", str(tarefa.minute or "").strip()),),
        }
        return ", ".join((tipos().get(str(tipo), str(tipo)), *quando.get(str(tipo), ())))

    def on_turn_on_off(self, param: Any) -> None:
        with TTransaction.open("communication"):
            tarefa = SystemSchedule(codigo_do_pedido(param))
            tarefa.active = "N" if tarefa.active == "Y" else "Y"
            tarefa.store()
        self._recarregar(param)

    def on_execute(self, param: Any) -> None:
        """Roda agora, com o resultado no log de agendamentos."""
        with TTransaction.open("communication"):
            tarefa = SystemSchedule(codigo_do_pedido(param))
        erro = SystemScheduleService._executar_e_registrar(tarefa, {})
        if erro:
            TMessage("error", erro)
        else:
            TToast.show("success", _t("Task finished"))
        self._recarregar(param)
