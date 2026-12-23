"""Mensagens não lidas, para o envelope da casca.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.communication.pecas import quanto_tempo
from app.lib.util.ApplicationTranslator import _t
from app.model.apoio import onde, usuario_da_sessao
from app.model.communication.messages.SystemMessage import SystemMessage
from nucleo.control import TAction
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.database import TTransaction

_MOSTRADAS = 5


class SystemMessageDropdown:
    @staticmethod
    def get_data() -> dict[str, Any] | None:
        """No formato `messages` da casca (contrato, seção 10). None para quem não pode abrir a caixa."""
        if not AdiantiCoreApplication.pode_executar("SystemMessageList", "filter_inbox"):
            return None
        with TTransaction.open("communication"):
            novas = onde(
                SystemMessage, viewed="N", removed="N", checked="N", system_user_to_id=usuario_da_sessao()
            )
            quantas = novas.count()
            itens = []
            for mensagem in novas.order_by("id", "desc").take(_MOSTRADAS).load():
                de = mensagem.get_user_from()
                itens.append(
                    {
                        "label": de.name if de else _t("Removed user"),
                        "text": f"{mensagem.subject} · {quanto_tempo(mensagem.dt_message)}",
                        "icon": "far:envelope",
                        "action": TAction(
                            ["SystemMessageFormView", "on_view"], {"id": mensagem.id}
                        ).to_json(),
                    }
                )
        acoes = [
            {
                "label": _t("Messages"),
                "icon": "fas:inbox",
                "action": TAction(["SystemMessageList", "filter_inbox"]).to_json(),
            }
        ]
        if AdiantiCoreApplication.pode_executar("SystemMessageForm", "on_clear"):
            acoes.append(
                {
                    "label": _t("Send message"),
                    "icon": "fas:pen",
                    "action": TAction(["SystemMessageForm", "on_clear"]).to_json(),
                }
            )
        return {"count": quantas, "items": itens, "actions": acoes}
