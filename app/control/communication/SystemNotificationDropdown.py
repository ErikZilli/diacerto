"""Avisos não lidos, para o sino da casca.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.communication.pecas import quanto_tempo
from app.lib.util.ApplicationTranslator import _t
from app.model.apoio import onde, usuario_da_sessao
from app.model.communication.SystemNotification import SystemNotification
from nucleo.control import TAction
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.relogio import agora
from nucleo.database import TFilter, TTransaction

_MOSTRADOS = 5


class SystemNotificationDropdown:
    @staticmethod
    def get_data() -> dict[str, Any] | None:
        """No formato `notifications` da casca (contrato, seção 10). None para quem não pode abrir a lista."""
        if not AdiantiCoreApplication.pode_executar("SystemNotificationList", "on_reload"):
            return None
        with TTransaction.open("communication"):
            avisos = onde(SystemNotification, checked="N", system_user_to_id=usuario_da_sessao())
            # um aviso pode ser marcado para outro dia
            avisos.add_filter(TFilter("dt_message", "<=", agora().strftime("%Y-%m-%d 23:59:59")))
            quantos = avisos.count()
            itens = [
                {
                    "label": aviso.subject,
                    "text": quanto_tempo(aviso.dt_message),
                    "icon": aviso.get_icon_ok() or "far:bell",
                    "action": TAction(["SystemNotificationFormView", "on_view"], {"id": aviso.id}).to_json(),
                }
                for aviso in avisos.order_by("id", "desc").take(_MOSTRADOS).load()
            ]
        ver = {
            "label": _t("View all"),
            "icon": "fas:list",
            "action": TAction(["SystemNotificationList", "on_reload"]).to_json(),
        }
        return {"count": quantos, "items": itens, "actions": [ver]}
