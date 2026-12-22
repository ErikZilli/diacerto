"""Agenda de mês, semana, dia e lista.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import datetime, timedelta
from typing import Any

from nucleo.control.taction import TAction
from nucleo.core.relogio import agora
from nucleo.util.endereco import cor_segura, endereco_seguro
from nucleo.widget.util.comum import (
    acao_que_grava,
    balao,
    compacto,
    data_iso,
    ler_data,
    parametro_invalido,
    simples,
)
from nucleo.widget.util.item_com_modelo import ComFormularios

_VISOES = {
    "dayGridMonth": "month",
    "timeGridWeek": "agendaWeek",
    "timeGridDay": "agendaDay",
    "listWeeky": "listWeek",
}
_MAIOR_INTERVALO = timedelta(days=366)


class TFullCalendar(ComFormularios):
    def __init__(self, current_date: Any = None, default_view: str = "month") -> None:
        super().__init__()
        self._current_date = current_date
        self._default_view = default_view
        self._min_time = "00:00:00"
        self._max_time = "24:00:00"
        self._enabled_days: list[int] | None = None
        self._popover: tuple[str, Any] | None = None
        self._resizable = True
        self._movable = True
        self._options: dict[str, Any] = {}
        self._full_height = False
        self._events: list[dict[str, Any]] = []
        self._reload_action: TAction | None = None
        self._event_action: TAction | None = None
        self._day_action: TAction | None = None
        self._update_action: TAction | None = None

    def set_option(self, option: str, value: Any) -> None:
        """`height` e `businessHours` (só `daysOfWeek`). As outras da biblioteca da origem não existem."""
        if option == "height":
            self._options["height"] = value
        elif option == "businessHours" and isinstance(value, Mapping):
            self._options["business_days"] = list(value.get("daysOfWeek") or [])
        else:
            raise parametro_invalido(option, "set_option()")

    def enable_full_height(self, full_height: bool = True) -> None:
        self._full_height = full_height

    def set_height(self, height: Any) -> None:
        self._options["height"] = height

    def set_time_range(self, min_time: str, max_time: str) -> None:
        self._min_time, self._max_time = min_time, max_time

    def enable_days(self, days: Iterable[int]) -> None:
        """Dias que aparecem. 0 é domingo."""
        self._enabled_days = list(days)

    def set_current_date(self, date: Any) -> None:
        self._current_date = date

    def set_current_view(self, view: str) -> None:
        self._default_view = view

    def set_reload_action(self, action: TAction) -> None:
        """Serviço que recebe `start` e `end` (ver `get_interval`) e devolve os eventos em `data`."""
        self._reload_action = action

    def set_event_click_action(self, action: TAction) -> None:
        """Recebe `id`, `key` e `view`."""
        self._event_action = action

    def set_day_click_action(self, action: TAction) -> None:
        """Recebe `date` e `view`."""
        self._day_action = action

    def set_event_update_action(self, action: TAction) -> None:
        """Mover e esticar. Recebe `id`, `key`, `start_time` e `end_time`."""
        self._update_action = action

    def enable_popover(self, title: str, content: Any) -> None:
        """Modelos com `{campo}` do objeto de cada evento. Chame antes de `add_event`."""
        self._popover = (title, content)

    def disable_resizing(self) -> None:
        self._resizable = False

    def disable_dragging(self) -> None:
        self._movable = False

    def disable_weekend(self) -> None:
        """Sábado e domingo ficam apagados, mas aparecem."""
        self._options["business_days"] = [1, 2, 3, 4, 5]

    def add_event(
        self,
        id: Any,
        title: Any,
        start: Any,
        end: Any = None,
        url: str | None = None,
        color: str | None = None,
        object: Any = None,
    ) -> dict[str, Any]:
        """`title` é um texto ou o resultado de `render_popover`. Devolve o evento."""
        evento = title if isinstance(title, dict) else {"title": simples(title)}
        if self._popover and object is not None:
            evento = {**evento, "popover": balao(*self._popover, object)}
        evento = compacto(
            {
                "id": simples(id),
                **evento,
                "start": data_iso(start, "add_event()"),
                "end": data_iso(end, "add_event()"),
                "url": endereco_seguro(url),
                "color": cor_segura(color),
            }
        )
        self._events.append(evento)
        return evento

    def get_events(self) -> list[dict[str, Any]]:
        """Eventos no formato do contrato: o que o serviço de `set_reload_action` passa a `devolver_dados`."""
        return self._events

    @staticmethod
    def render_popover(title: str, poptitle: str, popcontent: Any) -> dict[str, Any]:
        """Título com balão, para `add_event`."""
        return {"title": title, "popover": balao(poptitle, popcontent)}

    @staticmethod
    def get_interval(param: Mapping[str, Any]) -> tuple[datetime, datetime]:
        """`start` e `end` que o cliente mandou, conferidos: em ordem e com no máximo um ano."""
        inicio, fim = (ler_data(param.get(nome), "get_interval()") for nome in ("start", "end"))
        if not timedelta(0) < fim - inicio <= _MAIOR_INTERVALO:
            raise parametro_invalido(param.get("end"), "get_interval()")
        return inicio, fim

    def _props(self) -> dict[str, Any]:
        def pronta(acao: TAction | None) -> dict[str, Any] | None:
            return acao.to_json() if acao else None

        return {
            "current_date": data_iso(self._current_date or agora().date(), "set_current_date()"),
            "default_view": _VISOES.get(self._default_view, self._default_view),
            "min_time": self._min_time,
            "max_time": self._max_time,
            "enabled_days": self._enabled_days,
            **self._options,
            "full_height": self._full_height or None,
            "movable": self._movable,
            "resizable": self._resizable,
            "events": None if self._reload_action else self._events,
            "reload_action": pronta(self._reload_action),
            "event_click_action": pronta(self._event_action),
            "day_click_action": pronta(self._day_action),
            "event_update_action": acao_que_grava(self._update_action),
        }
