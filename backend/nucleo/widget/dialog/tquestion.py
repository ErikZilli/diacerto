"""Pergunta de sim ou não.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.control.taction import TAction
from nucleo.core.contexto import emitir_comando


class TQuestion:
    def __init__(
        self,
        message: str,
        action_yes: TAction | None = None,
        action_no: TAction | None = None,
        title_msg: str = "",
        label_yes: str = "",
        label_no: str = "",
    ) -> None:
        campos: dict[str, Any] = {
            "title": title_msg,
            "action_yes": action_yes.to_json() if action_yes else None,
            "action_no": action_no.to_json() if action_no else None,
            "label_yes": label_yes,
            "label_no": label_no,
        }
        emitir_comando("question", text=message, **{k: v for k, v in campos.items() if v})
