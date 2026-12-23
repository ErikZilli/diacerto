"""Monta o e-mail com as preferências do sistema e entrega ao TMail (simulado).

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Any

from app.lib.util.ApplicationTranslator import _t
from app.lib.util.TMail import TMail
from app.model.admin.SystemPreference import SystemPreference
from app.model.apoio import transacao
from nucleo.core import AdiantiApplicationConfig
from nucleo.core.excecoes import NucleoError


class MailService:
    @staticmethod
    def get_sender() -> str:
        """Endereço de origem (preferência `mail_from`), ou erro se não foi configurado."""
        with transacao("permission"):
            remetente = str(SystemPreference.get_preference("mail_from") or "").strip()
        if not remetente:
            raise NucleoError(_t("No e-mail sender configured"))
        return remetente

    @staticmethod
    def send(
        tos: str | Iterable[str],
        subject: str,
        body: str,
        bodytype: str = "text",
        attachs: Iterable[Sequence[str]] = (),
        secret: str = "",
        ticket_owner: Any = None,
    ) -> None:
        """`tos` é lista ou texto separado por vírgula ou ponto e vírgula. `attachs`: `[(caminho, nome)]`.
        `secret`: trecho do corpo que não pode ficar no banco nem em log, como o código do link de senha.
        `ticket_owner`: quem abriu, quando o e-mail é um chamado de suporte."""
        remetente = MailService.get_sender()
        geral = AdiantiApplicationConfig.get().get("general", {})
        mail = TMail()
        mail.set_from(remetente, geral.get("title") or geral.get("application"))
        destinos = tos.replace(",", ";").split(";") if isinstance(tos, str) else tos
        for destino in destinos:
            if destino.strip():
                mail.add_address(destino)
        mail.set_subject(subject)
        for anexo in attachs:
            mail.add_attach(*anexo)
        if bodytype == "text":
            mail.set_text_body(body)
        else:
            mail.set_html_body(body)
        if secret:
            mail.add_secret(secret)
        mail.set_ticket_owner(ticket_owner)
        mail.send()
