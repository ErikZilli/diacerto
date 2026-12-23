"""Mensagem com botão de fechar.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from nucleo.control.taction import TAction
from nucleo.core.contexto import emitir_comando


class TMessage:
    def __init__(self, type: str, message: str, action: TAction | None = None, title_msg: str = "") -> None:
        """`type`: info, warning ou error. `action` roda ao fechar."""
        emitir_comando(
            "message",
            kind=type,
            text=message,
            **({"title": title_msg} if title_msg else {}),
            **({"action": action.to_json()} if action else {}),
        )
