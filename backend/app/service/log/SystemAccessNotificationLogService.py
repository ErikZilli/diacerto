"""Aviso por e-mail de que alguém entrou na conta.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from app.lib.util.ApplicationTranslator import _t
from app.lib.util.EmailTemplate import EmailTemplate
from app.lib.util.MailService import MailService
from app.model.apoio import data_e_hora, transacao
from app.model.log.SystemAccessNotificationLog import SystemAccessNotificationLog
from app.service.log.acesso import quem
from nucleo.core import AdiantiApplicationConfig
from nucleo.core.excecoes import ValidacaoError
from nucleo.core.relogio import agora_texto
from nucleo.database import TRepository, TTransaction
from nucleo.registry import TSession
from nucleo.validator import TEmailValidator


class SystemAccessNotificationLogService:
    @staticmethod
    def _ligado() -> bool:
        geral = AdiantiApplicationConfig.get().get("general", {})
        return str(geral.get("notification_login") or "0") == "1"

    @classmethod
    def register_login(cls) -> None:
        """Põe o aviso na fila. Quem envia é o SystemAccessNotificationJob."""
        email = TSession.get_value("usermail")
        if not cls._ligado() or not email:
            return
        acesso = quem()
        with transacao("log"):
            SystemAccessNotificationLog.create(
                {
                    "email": email,
                    "login": acesso["login"],
                    "login_time": agora_texto(),
                    "ip_address": acesso["access_ip"],
                }
            )

    @classmethod
    def send_notification_login(cls) -> int:
        """Envia os avisos da fila e devolve quantos foram. Se o envio falhar, o aviso continua na fila."""
        if not cls._ligado():
            return 0
        with transacao("log"):
            avisos = TRepository(SystemAccessNotificationLog).order_by("id").load()
        geral = AdiantiApplicationConfig.get().get("general", {})
        titulo = str(geral.get("title") or "")
        enviados = 0
        for aviso in avisos:
            dados = aviso.to_array()  # apagar limpa o objeto
            try:
                TEmailValidator().validate("E-mail", dados["email"])
                valido = True
            except ValidacaoError:
                valido = False  # nunca vai dar certo: sai da fila sem envio
            with TTransaction.open("log"):
                aviso.delete()
                if valido:
                    texto = _t(
                        "You have just logged in to ^1. If it was not you, change your password and contact "
                        "technical support",
                        titulo,
                    )
                    assunto = _t("Login to your account")
                    linhas = {
                        "content": texto,
                        "login": dados["login"],
                        "login_time": data_e_hora(dados["login_time"]),
                        "ip_address": dados["ip_address"],
                    }
                    corpo = EmailTemplate.render("system/admin/access_notification.html", assunto, linhas)
                    MailService.send(dados["email"], assunto, corpo, "html")
                    enviados += 1
        return enviados
