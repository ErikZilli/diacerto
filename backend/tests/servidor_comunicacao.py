"""O servidor de `servidor_app`, com mensagens e avisos, para os prints das telas de Comunicação."""

from __future__ import annotations

from datetime import timedelta

from app.model.communication.messages.SystemMessage import SystemMessage
from app.model.communication.messages.SystemMessageTag import SystemMessageTag
from app.model.communication.SystemNotification import SystemNotification
from nucleo.core.relogio import agora
from nucleo.database import TTransaction
from tests.servidor_app import app


def _ha(minutos: int) -> str:
    return (agora() - timedelta(minutes=minutos)).strftime("%Y-%m-%d %H:%M:%S")


_MENSAGENS = (
    (6, "Troca de turno", "<p>Posso trocar o sábado com o Bruno?</p>", 4500),
    (4, "Planilha de dezembro", "<p>Segue a planilha conferida.</p>", 1500),
    (3, "Reunião de quinta", "<p>Confirma às 14h?</p><ul><li>Metas</li><li>Agenda de janeiro</li></ul>", 95),
    (
        2,
        "Contrato da Unidade B",
        "<p>O contrato novo já está na pasta. <b>Falta a sua assinatura.</b></p>",
        12,
    ),
)
with TTransaction.open("communication"):
    for _i, (_de, _assunto, _texto, _minutos) in enumerate(_MENSAGENS):
        _mensagem = SystemMessage.create(
            {
                "system_user_id": _de,
                "system_user_to_id": 1,
                "subject": _assunto,
                "message": _texto,
                "dt_message": _ha(_minutos),
                "checked": "N",
                "removed": "N",
                "viewed": "Y" if _i < 2 else "N",
            }
        )
        if _i in (1, 3):
            SystemMessageTag.create(
                {"system_message_id": _mensagem.id, "tag": "contratos" if _i == 3 else "financeiro"}
            )
    for _assunto, _texto, _url, _rotulo, _icone, _lido, _minutos in (
        ("Senha trocada", "Sua senha foi trocada.", "", "", "fas:lock", "Y", 2900),
        ("Rotina concluída", "A limpeza semanal terminou sem erros.", "", "", "fas:check", "N", 200),
        (
            "Contrato para assinar",
            "Ana Prado pediu a sua assinatura.",
            "class=SystemMessageFormView&method=on_view&id=4",
            "Ver mensagem",
            "fas:file-signature",
            "N",
            10,
        ),
    ):
        SystemNotification.create(
            {
                "system_user_id": 1,
                "system_user_to_id": 1,
                "subject": _assunto,
                "message": _texto,
                "dt_message": _ha(_minutos),
                "action_url": _url,
                "action_label": _rotulo,
                "icon": _icone,
                "checked": _lido,
            }
        )

__all__ = ["app"]
