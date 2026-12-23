"""Relógio injetado (ADR 0003): nenhum código do Núcleo lê a hora do sistema direto."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol
from zoneinfo import ZoneInfo

from nucleo.core.contexto import estado_requisicao


class Relogio(Protocol):
    def agora(self) -> datetime: ...


_fuso = "America/Sao_Paulo"
_relogio = estado_requisicao("nucleo_relogio")


class RelogioReal:
    """Hora do servidor, no fuso da aplicação."""

    def agora(self) -> datetime:
        return datetime.now(ZoneInfo(_fuso))


def definir_fuso(fuso: str) -> None:
    global _fuso
    ZoneInfo(fuso)  # fuso inválido falha aqui, na partida
    _fuso = fuso


def fuso_atual() -> str:
    return _fuso


def definir_relogio(relogio: Relogio | None) -> None:
    """Troca o relógio da requisição atual. None volta para a hora do servidor."""
    _relogio.set(relogio)


def relogio_atual() -> Relogio | None:
    """O que foi posto em `definir_relogio`, para levar a outra linha de execução."""
    relogio: Relogio | None = _relogio.get()
    return relogio


def agora() -> datetime:
    relogio: Relogio = _relogio.get() or RelogioReal()
    return relogio.agora()


def agora_texto() -> str:
    """Data e hora no formato gravado no banco (Y-m-d H:i:s da origem)."""
    return agora().strftime("%Y-%m-%d %H:%M:%S")
