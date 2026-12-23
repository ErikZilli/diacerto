"""Abre um chamado: manda um e-mail (simulado) ao endereço de suporte das Preferências.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from html import escape
from pathlib import Path
from typing import Any

from app.lib.control.communication.pecas import empilhar
from app.lib.util.ApplicationTranslator import _t
from app.lib.util.MailService import MailService
from app.model.admin.SystemPreference import SystemPreference
from app.model.apoio import transacao, usuario_da_sessao
from app.model.communication.cota import conferir_cota, conferir_ritmo_dos_chamados, dos_envios, tamanho
from app.service.log.acesso import quem_personifica
from nucleo.control import TAction, TPage, TWindow
from nucleo.core import AdiantiApplicationConfig
from nucleo.core.arquivos import consumir_envio
from nucleo.core.excecoes import NucleoError, PermissaoNegadaError
from nucleo.database import TTransaction
from nucleo.registry import TSession
from nucleo.validator import TMaxLengthValidator, TRequiredValidator
from nucleo.widget.dialog import TToast
from nucleo.widget.form import TEntry, THtmlEditor, TMultiFile
from nucleo.wrapper import BootstrapFormBuilder

_ANEXOS = "attachments"
_TEXTO_KB = 50


class SystemSupportForm(TPage):
    def __init__(self, param: Any = None) -> None:
        if not _ligado():  # antes de tudo: vale para abrir e para enviar
            raise PermissaoNegadaError(_t("Permission denied"))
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

    @classmethod
    def is_available(cls) -> bool:
        """Se o menu mostra o item: ligado e com para quem mandar."""
        return _ligado() and bool(cls.get_support_mail())

    def on_send(self, param: Any = None) -> None:
        self.form.validate()
        dados = self.form.get_data()
        suporte = self.get_support_mail()
        if not suporte:
            raise NucleoError(_t("No support e-mail configured"))
        if tamanho(dados.message) > _TEXTO_KB * 1024:
            raise NucleoError(_t("The message is too long: at most ^1 KB", _TEXTO_KB))
        MailService.get_sender()  # antes dos anexos: cada envio só pode ser usado uma vez
        envios = getattr(dados, _ANEXOS, None) or []
        corpo = _quem_pede() + str(dados.message)
        anexos: list[tuple[str, str]] = []
        try:
            with TTransaction.open("communication"):
                conferir_ritmo_dos_chamados()
                conferir_cota(dos_envios(envios))
                for envio in envios:
                    caminho, nome = consumir_envio(envio.get("upload_id"), _ANEXOS)
                    anexos.append((str(caminho), nome))
                MailService.send(
                    suporte, dados.subject, corpo, "html", anexos, ticket_owner=usuario_da_sessao()
                )
        finally:
            for enviado, _ in anexos:
                Path(enviado).unlink(missing_ok=True)
        TToast.show("success", _t("Message sent successfully"))
        TWindow.close_window()


def _ligado() -> bool:
    opcoes = AdiantiApplicationConfig.get().get("template", {}).get("navbar", {})
    return str(opcoes.get("has_support_form")) == "1"


def _quem_pede() -> str:
    """A origem não diz quem abriu o chamado, e o suporte não teria a quem responder."""
    pessoa = f"{TSession.get_value('username')} ({TSession.get_value('login')})"
    if abriu := quem_personifica():
        pessoa = _t("^1 (opened by ^2)", pessoa, abriu)
    partes = (pessoa, TSession.get_value("usermail"), TSession.get_value("userunitname"))
    return f"<p>{escape(' · '.join(str(parte) for parte in partes if parte))}</p>"
