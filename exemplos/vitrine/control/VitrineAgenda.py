from datetime import datetime
from typing import Any

from exemplos.vitrine.model.Reserva import Reserva
from exemplos.vitrine.model.Sala import Sala
from nucleo.control import TAction, TPage
from nucleo.core.contexto import devolver_dados
from nucleo.core.excecoes import NucleoError
from nucleo.core.relogio import agora
from nucleo.database import TCriteria, TFilter, TRepository, TTransaction
from nucleo.widget.container import TPanelGroup
from nucleo.widget.dialog import TToast
from nucleo.widget.util import TFullCalendar, TGantt


class VitrineAgenda(TPage):
    """Agenda dos compromissos e Gantt das tarefas. Mover ou esticar grava no banco."""

    def __init__(self, param: Any = None) -> None:
        super().__init__()
        self.set_page_title("Agenda e Gantt")
        hoje = agora()
        agenda = TFullCalendar(f"{hoje:%Y-%m-%d}", "month")
        agenda.set_time_range("07:00:00", "20:00:00")
        agenda.disable_weekend()
        agenda.set_reload_action(TAction([VitrineAgenda, "on_eventos"], {"static": "1"}))
        agenda.set_event_click_action(_acao("on_ver"))
        agenda.set_event_update_action(_acao("on_mover"))

        gantt = TGantt(TGantt.MODE_DAYS, "sm")
        gantt.set_title("Tarefas por equipe")
        gantt.set_start_date(f"{hoje:%Y-%m-%d}")
        gantt.set_event_click_action(_acao("on_ver"))
        gantt.enable_drag_event(_acao("on_mover"))
        with TTransaction.open("exemplo"):
            for sala in TRepository(Sala).load(TCriteria.create({}, {"order": "id"})):
                gantt.add_row(sala.id, sala.nome)
            obras = TCriteria()
            obras.add(TFilter("tipo", "=", "obra"))
            for obra in TRepository(Reserva).load(obras):
                gantt.add_event(
                    obra.id, obra.sala_id, obra.titulo, obra.inicio, obra.fim, obra.cor, obra.andamento
                )
        self.add(TPanelGroup.pack("Agenda dos compromissos", agenda), TPanelGroup.pack("Gantt", gantt))

    @staticmethod
    def on_eventos(param: Any) -> None:
        """Só o período que está na tela."""
        inicio, fim = TFullCalendar.get_interval(param)
        criterio = TCriteria()
        criterio.add(TFilter("tipo", "=", "visita"))
        criterio.add(TFilter("inicio", ">=", f"{inicio:%Y-%m-%d %H:%M:%S}"))
        criterio.add(TFilter("inicio", "<", f"{fim:%Y-%m-%d %H:%M:%S}"))
        agenda = TFullCalendar()
        agenda.enable_popover("{titulo}", "Com {vendedor}")
        with TTransaction.open("exemplo"):
            for visita in TRepository(Reserva).load(criterio):
                agenda.add_event(
                    visita.id, visita.titulo, visita.inicio, visita.fim, None, visita.cor, visita
                )
        devolver_dados(agenda.get_events())

    @staticmethod
    def on_ver(param: Any) -> None:
        with TTransaction.open("exemplo"):
            reserva = _reserva(param)
        TToast.show("info", f"{reserva.titulo}, com {reserva.vendedor}")

    @staticmethod
    def on_mover(param: Any) -> None:
        try:
            inicio, fim = (datetime.fromisoformat(str(param.get(n))) for n in ("start_time", "end_time"))
        except ValueError:
            raise NucleoError("Período inválido.") from None
        if fim <= inicio:
            raise NucleoError("O fim precisa ser depois do início.")
        with TTransaction.open("exemplo"):
            reserva = _reserva(param)
            reserva.inicio, reserva.fim = f"{inicio:%Y-%m-%d %H:%M:%S}", f"{fim:%Y-%m-%d %H:%M:%S}"
            reserva.store()
        TToast.show("success", f"{reserva.titulo}: {inicio:%d/%m %H:%M}")


def _acao(metodo: str) -> TAction:
    return TAction([VitrineAgenda, metodo], {"static": "1"})


def _reserva(param: Any) -> Any:
    reserva = Reserva.find(param.get("key"))
    if reserva is None:
        raise NucleoError("Reserva não encontrada.")
    return reserva
