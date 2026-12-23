"""Abre um chamado: manda um e-mail (simulado) ao endereço de suporte das Preferências.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from html import escape
from pathlib import Path
from typing import Any

from app.control.communication.pecas import empilhar
from app.lib.util.ApplicationTranslator import _t
from app.lib.util.MailService import MailService
from app.model.admin.SystemPreference import SystemPreference
from app.model.apoio import transacao
from app.service.log.acesso import quem_personifica
from nucleo.control import TAction, TPage, TWindow
from nucleo.core.arquivos import consumir_envio
from nucleo.core.excecoes import NucleoError
from nucleo.registry import TSession
from nucleo.validator import TMaxLengthValidator, TRequiredValidator
from nucleo.widget.dialog import TToast
from nucleo.widget.form import TEntry, THtmlEditor, TMultiFile
from nucleo.wrapper import BootstrapFormBuilder

_ANEXOS = "attachments"


class SystemSupportForm(TPage):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title(_t("Open ticket"))
        self.set_target_container("adianti_right_panel")
        assunto = TEntry("subject")
        assunto.set_size("100%")
        assunto.set_max_length(200)
        assunto.add_validation(_t("Subject"), TRequiredValidator())
        assunto.add_validation(_t("Subject"), TMaxLengthValidator(), [200])
        mensagem = THtmlEditor("message")
        mensagem.set_size("100%", 300)
        mensagem.add_validation(_t("Message"), TRequiredValidator())
        self.form = BootstrapFormBuilder("form_SystemSupport")
        for rotulo, campo in (
            (_t("Subject"), assunto),
            (_t("Message"), mensagem),
            (_t("Attachments"), TMultiFile(_ANEXOS)),
        ):
            empilhar(self.form, rotulo, campo)
        enviar = self.form.add_action(
            _t("Send"), TAction([self, "on_send"], {"static": "1"}), "far:paper-plane"
        )
        enviar.add_style_class("btn-primary")
        self.add(self.form)

    @staticmethod
    def get_support_mail() -> str:
        """Endereço de suporte (preferência `mail_support`), ou vazio."""
        with transacao("permission"):
            return str(SystemPreference.get_preference("mail_support") or "").strip()

    def on_send(self, param: Any = None) -> None:
        self.form.validate()
        dados = self.form.get_data()
        suporte = self.get_support_mail()
        if not suporte:
            raise NucleoError(_t("No support e-mail configured"))
        MailService.get_sender()  # antes dos anexos: cada envio só pode ser usado uma vez
        anexos: list[tuple[str, str]] = []
        try:
            for envio in getattr(dados, _ANEXOS, None) or ():
                caminho, nome = consumir_envio(envio.get("upload_id"), _ANEXOS)
                anexos.append((str(caminho), nome))
            MailService.send(suporte, dados.subject, _quem_pede() + str(dados.message), "html", anexos)
        finally:
            for enviado, _ in anexos:
                Path(enviado).unlink(missing_ok=True)
        TToast.show("success", _t("Message sent successfully"))
        TWindow.close_window()


def _quem_pede() -> str:
    """A origem não diz quem abriu o chamado, e o suporte não teria a quem responder."""
    pessoa = f"{TSession.get_value('username')} ({TSession.get_value('login')})"
    if abriu := quem_personifica():
        pessoa = _t("^1 (opened by ^2)", pessoa, abriu)
    partes = (pessoa, TSession.get_value("usermail"), TSession.get_value("userunitname"))
    return f"<p>{escape(' · '.join(str(parte) for parte in partes if parte))}</p>"
