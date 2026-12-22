"""Gantt: linhas por recurso e barras no tempo.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import re
from calendar import monthrange
from collections.abc import Callable
from datetime import date, timedelta
from typing import Any

from nucleo.control.taction import TAction
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.relogio import agora
from nucleo.util.endereco import cor_segura
from nucleo.util.std_class import StdClass, ler_propriedade
from nucleo.widget.base.telement import desenhar
from nucleo.widget.util.comum import (
    acao_que_grava,
    balao,
    chave_do_objeto,
    compacto,
    data_iso,
    ler_data,
    parametro_invalido,
    simples,
)
from nucleo.widget.util.item_com_modelo import ComFormularios
from nucleo.widget.util.taction_link import TActionLink
from nucleo.widget.util.tdrop_down import TDropDown

_t = AdiantiCoreTranslator.translate
_INTERVALO = re.compile(r"\s*(\d{1,4})\s*(day|week|month|year)s?\s*")


class TGantt(ComFormularios):
    MODE_DAYS = "MODE_DAYS"
    MODE_MONTHS = "MODE_MONTHS"
    MODE_DAYS_WITH_HOUR = "MODE_DAYS_WITH_HOUR"
    MODE_MONTHS_WITH_DAY = "MODE_MONTHS_WITH_DAY"
    SIZES = ("xs", "sm", "md", "lg")

    def __init__(self, view_mode: str, size: str = "md") -> None:
        super().__init__()
        self._view_mode = view_mode
        self._size = "md"
        self.set_size_mode(size)
        self._title = ""
        self._rows: list[dict[str, Any]] = []
        self._events: list[dict[str, Any]] = []
        self._start: date = agora().date()
        self._end: date = self._start
        self._interval = ""
        por_dia = view_mode in (self.MODE_DAYS, self.MODE_DAYS_WITH_HOUR)
        self.set_interval("15 days" if por_dia else "2 month")
        self._flags: dict[str, bool] = {}
        self._header: list[tuple[Any, TAction | None]] = []
        self._view_button: tuple[Any, ...] | None = None
        self._size_button: tuple[Any, ...] | None = None
        self._time_title: Callable[..., Any] | None = None
        self._event_label: Callable[..., Any] | None = None
        self._reload_action: TAction | None = None
        self._day_action: TAction | None = None
        self._event_action: TAction | None = None
        self._update_action: TAction | None = None
        self._minutes_step: int | None = None

    # --- período e aparência ---

    def set_view_mode(self, view_mode: str) -> None:
        self._view_mode = view_mode

    def get_view_mode(self) -> str:
        return self._view_mode

    def set_title(self, title: str) -> None:
        self._title = title

    def set_size_mode(self, size: str) -> None:
        if size not in self.SIZES:
            raise parametro_invalido(size, "set_size_mode()")
        self._size = size

    def get_size_mode(self) -> str:
        return self._size

    def set_transformer_time_title(self, transformer: Callable[..., Any]) -> None:
        """Texto do período no topo. Recebe início, fim e eventos."""
        self._time_title = transformer

    def set_transformer_event_label(self, transform_event_label: Callable[..., Any]) -> None:
        """Texto da barra. Recebe o evento, todos os eventos e `[início, fim]`."""
        self._event_label = transform_event_label

    def set_start_date(self, date: Any) -> None:
        self._start = ler_data(date, "set_start_date()").date()
        self.set_interval(self._interval)

    def get_start_date(self) -> str:
        return self._start.isoformat()

    def get_end_date(self) -> str:
        return self._end.isoformat()

    def set_interval(self, interval: str = "1 month") -> None:
        """`15 days`, `2 weeks`, `1 month` ou `1 year`, a partir da data de início."""
        self._interval = interval
        self._end = _somar(self._start, interval) - timedelta(days=1)
        if self._view_mode == self.MODE_MONTHS:  # coluna de mês é sempre o mês inteiro
            self._start = self._start.replace(day=1)
            self._end = _fim_do_mes(self._end)

    def remove_space_between_events(self) -> None:
        self._flags["remove_space"] = True

    def enable_striped_months(self) -> None:
        self._flags["striped_months"] = True

    def enable_striped_rows(self) -> None:
        self._flags["striped_rows"] = True

    def enable_full_hours(self) -> None:
        self._flags["full_hours"] = True

    def enable_drag_scroll(self) -> None:
        self._flags["drag_scroll"] = True

    # --- ações ---

    def set_reload_action(self, reload_action: TAction) -> None:
        """Botões de período. Recebe `start_time` e `end_time`, e também `view_mode` ou `size_mode`."""
        self._reload_action = reload_action

    def set_day_click_action(self, action: TAction) -> None:
        """Clique no espaço vazio. Recebe `start_time`, `group_id` e `group_title`."""
        self._day_action = action

    def set_event_click_action(self, action: TAction) -> None:
        """Recebe `id` e `key`."""
        self._event_action = action

    def enable_drag_event(self, update_action: TAction, minutes_step: int = 1440) -> None:
        """Mover e esticar. Recebe `id`, `key`, `start_time` e `end_time`."""
        self._update_action, self._minutes_step = update_action, minutes_step

    def add_header_action(self, action: TAction, label: str = "", icon: Any = None) -> TActionLink:
        """A ação recebe também o período, os ids dos eventos e os modos da tela."""
        botao = TActionLink(label, icon=icon)
        botao.add_style_class("btn")
        self._header.append((botao, action))
        return botao

    def add_header_widget(self, widget: Any) -> Any:
        self._header.append((widget, None))
        return widget

    def enable_view_mode_button(
        self, with_label: bool = True, with_icon: bool = True, label: str | None = None, icon: Any = None
    ) -> None:
        self._view_button = (with_label, with_icon, label, icon)

    def enable_size_mode_button(
        self, with_label: bool = True, with_icon: bool = True, label: str | None = None, icon: Any = None
    ) -> None:
        self._size_button = (with_label, with_icon, label, icon)

    # --- linhas e eventos ---

    def add_row(self, id: Any, label: str) -> None:
        self._rows.append({"id": simples(id), "title": label})

    def clear_events(self) -> None:
        self._events = []

    @staticmethod
    def render_popover(title: str, poptitle: str, popcontent: Any) -> dict[str, Any]:
        """Título com balão, para `add_event`."""
        return {"title": title, "popover": balao(poptitle, popcontent)}

    def add_event(
        self,
        id: Any,
        row_id: Any,
        title: Any,
        start_time: Any,
        end_time: Any,
        color: str | None = None,
        percent: Any = None,
    ) -> None:
        """`title` é um texto ou o resultado de `render_popover`."""
        self._events.append(
            compacto(
                {
                    "id": simples(id),
                    "row_id": simples(row_id),
                    **(title if isinstance(title, dict) else {"title": simples(title)}),
                    "start_time": data_iso(start_time, "add_event()"),
                    "end_time": data_iso(end_time, "add_event()"),
                    "color": cor_segura(color),
                    "percent": simples(percent),
                }
            )
        )

    def add_object(self, object: Any) -> None:
        """Usa os campos dos dados `group_field`, `title_field`, `start_field`, `end_field`, `color_field` e
        `percent_field`, e o modelo de balão de `attributes["popover"]`."""

        def ler(nome: str) -> Any:
            campo = str(self.get_metadata(f"{nome}_field") or "")
            if campo.startswith("["):  # "[tabela->coluna]"
                campo = campo[1:-1].partition("->")[2]
            return ler_propriedade(object, campo) if campo else None

        titulo = {"title": simples(ler("title"))}
        modelo = (self.get_metadata("attributes") or {}).get("popover")
        if modelo:
            titulo["popover"] = balao("", modelo, object)
        campos = [ler(nome) for nome in ("start", "end", "color", "percent")]
        self.add_event(chave_do_objeto(object), ler("group"), titulo, *campos)

    # --- JSON ---

    def _navegacao(self) -> dict[str, Any] | None:
        if not self._reload_action:
            return None
        um_dia, hoje = timedelta(days=1), agora().date()
        periodos = {
            "previous": (_somar(self._start, self._interval, -1), self._start - um_dia),
            "today": (hoje, _somar(hoje, self._interval)),
            "next": (self._end + um_dia, _fim_do_mes(_somar(self._end, self._interval))),
        }
        return {
            nome: self._reload_action.clone_with_parameters(
                {"start_time": inicio.isoformat(), "end_time": fim.isoformat()}
            ).to_json()
            for nome, (inicio, fim) in periodos.items()
        }

    def _botao_de_modo(
        self,
        opcoes: tuple[Any, ...] | None,
        padrao: tuple[str, str],
        campo: str,
        atual: str,
        modos: dict[str, str],
    ) -> list[TDropDown]:
        if opcoes is None or self._reload_action is None:
            return []
        com_rotulo, com_icone, rotulo, imagem = opcoes
        nome = rotulo or _t(padrao[0])
        lista = TDropDown(
            nome if com_rotulo else "", (imagem or padrao[1]) if com_icone else None, title=nome
        )
        for modo, titulo in modos.items():
            acao = self._reload_action.clone_with_parameters({campo: modo, "register_state": "false"})
            lista.add_action(_t(titulo), acao, "fas:circle" if modo == atual else "far:circle")
        return [lista]

    def _cabecalho(self) -> list[Any]:
        contexto = {
            "start_time": self.get_start_date(),
            "end_time": self.get_end_date(),
            "interval": self._interval,
            "event_ids": [evento["id"] for evento in self._events],
            "view_mode": self._view_mode,
            "size_mode": self._size,
        }
        pecas = []
        for peca, acao in self._header:
            if acao:
                peca.set_action(acao.clone_with_parameters(contexto))
            pecas.append(peca)
        modos = {
            self.MODE_MONTHS: "Months",
            self.MODE_MONTHS_WITH_DAY: "Months with days",
            self.MODE_DAYS: "Days",
            self.MODE_DAYS_WITH_HOUR: "Days with hours",
        }
        tamanhos = {"lg": "Large", "md": "Medium", "sm": "Small", "xs": "Condensed"}
        pecas += self._botao_de_modo(
            self._view_button, ("View mode", "fas:eye"), "view_mode", self._view_mode, modos
        )
        pecas += self._botao_de_modo(
            self._size_button, ("Zoom mode", "fas:search"), "size_mode", self._size, tamanhos
        )
        return desenhar(pecas)

    def _clique(self, acao: TAction | None) -> dict[str, Any] | None:
        """Clique abre por cima da tela: não entra no histórico do navegador."""
        if acao is None:
            return None
        modos = {"view_mode": self._view_mode, "size_mode": self._size, "register_state": "false"}
        return acao.clone_with_parameters(modos).to_json()

    def _props(self) -> dict[str, Any]:
        periodo = [self.get_start_date(), self.get_end_date()]
        eventos = self._events
        if self._event_label:
            todos = [StdClass(evento) for evento in eventos]
            rotulos = [simples(self._event_label(evento, todos, periodo)) for evento in todos]
            eventos = [{**evento, "title": rotulo} for evento, rotulo in zip(eventos, rotulos, strict=True)]
        modos = {"view_mode": self._view_mode, "size_mode": self._size}
        mudar = self._update_action and self._update_action.clone_with_parameters(modos)
        return {
            "title": self._title or None,
            "time_title": simples(self._time_title(*periodo, eventos)) if self._time_title else None,
            "view_mode": self._view_mode,
            "size": self._size,
            "start_date": periodo[0],
            "end_date": periodo[1],
            "rows": self._rows,
            "events": eventos,
            "header": self._cabecalho() or None,
            "navigation": self._navegacao(),
            **self._flags,
            "day_click_action": self._clique(self._day_action),
            "event_click_action": self._clique(self._event_action),
            "event_update_action": acao_que_grava(mudar),
            "minutes_step": self._minutes_step,
        }


def _somar(dia: date, intervalo: str, sinal: int = 1) -> date:
    """31/01 mais um mês é o último dia de fevereiro."""
    achado = _INTERVALO.fullmatch(intervalo)
    if not achado:
        raise parametro_invalido(intervalo, "set_interval()")
    quantos, unidade = sinal * int(achado[1]), achado[2]
    if unidade in ("day", "week"):
        return dia + timedelta(days=quantos * (7 if unidade == "week" else 1))
    ano, mes = divmod(dia.year * 12 + dia.month - 1 + quantos * (12 if unidade == "year" else 1), 12)
    return date(ano, mes + 1, min(dia.day, monthrange(ano, mes + 1)[1]))


def _fim_do_mes(dia: date) -> date:
    return dia.replace(day=monthrange(dia.year, dia.month)[1])
