"""Escrever, responder e encaminhar uma mensagem.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from html import escape
from typing import Any

from app.control.communication.messages.pastas import minha_mensagem
from app.control.communication.pecas import empilhar
from app.lib.util.ApplicationTranslator import _t
from app.model.apoio import codigo_do_pedido, data_e_hora, eh_o_usuario_da_sessao, usuario_da_sessao
from app.model.communication.alcance import conferir_alcance, quem_alcanco
from app.model.communication.cota import conferir_cota, dos_envios, maximo_de_destinatarios, tamanho
from app.model.communication.messages.SystemMessage import SystemMessage
from nucleo.base import AdiantiFileSaveTrait
from nucleo.control import TAction, TPage, TWindow
from nucleo.core.excecoes import NucleoError
from nucleo.core.relogio import agora_texto
from nucleo.database import TTransaction
from nucleo.util.std_class import StdClass
from nucleo.validator import TMaxLengthValidator, TRequiredValidator
from nucleo.widget.base import TScript
from nucleo.widget.dialog import TToast
from nucleo.widget.form import TEntry, THtmlEditor, TMultiFile
from nucleo.widget.wrapper import TDBMultiSearch
from nucleo.wrapper import BootstrapFormBuilder

_PASTA = "files/system/messages"


class SystemMessageForm(AdiantiFileSaveTrait, TPage):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title(_t("Send message"))
        self.set_target_container("adianti_right_panel")
        para = TDBMultiSearch(
            "system_user_to_id", "permission", "SystemUser", "id", "name", "name", quem_alcanco()
        )
        para.set_min_length(0)
        para.set_max_size(maximo_de_destinatarios())
        para.set_size("100%")
        para.add_validation(_t("To"), TRequiredValidator())
        assunto = TEntry("subject")
        assunto.set_size("100%")
        assunto.set_max_length(200)
        assunto.add_validation(_t("Subject"), TRequiredValidator())
        assunto.add_validation(_t("Subject"), TMaxLengthValidator(), [200])
        mensagem = THtmlEditor("message")
        mensagem.set_size("100%", 300)
        mensagem.add_validation(_t("Message"), TRequiredValidator())
        anexos = TMultiFile("attachments")
        self.form = BootstrapFormBuilder("form_SystemMessage")
        for rotulo, campo in (
            (_t("To"), para),
            (_t("Subject"), assunto),
            (_t("Message"), mensagem),
            (_t("Attachments"), anexos),
        ):
            empilhar(self.form, rotulo, campo)
        enviar = self.form.add_action(
            _t("Send"), TAction([self, "on_send"], {"static": "1"}), "far:paper-plane"
        )
        enviar.add_style_class("btn-primary")
        self.form.add_action_link(_t("Clear"), TAction([self, "on_clear"]), "fas:eraser red")
        self.add(self.form)

    def on_clear(self, param: Any = None) -> None:
        """Formulário em branco."""

    def on_load(self, param: Any = None) -> None:
        """Já com o destinatário, vindo dos contatos."""
        para = (param or {}).get("system_user_to_id")
        self.form.set_data(StdClass(system_user_to_id=[para] if para else None))

    def on_reply(self, param: Any) -> None:
        with TTransaction.open("communication"):
            mensagem = minha_mensagem(param)
            minha = eh_o_usuario_da_sessao(mensagem.system_user_id)
            para = mensagem.system_user_to_id if minha else mensagem.system_user_id
            conferir_alcance({para})
            self.form.set_data(
                StdClass(
                    system_user_to_id=[para],
                    subject=_com_prefixo("RE: ", mensagem.subject),
                    message=f"<p></p>{_citada(mensagem, _t('Replied message'))}",
                )
            )

    def on_forward(self, param: Any) -> None:
        with TTransaction.open("communication"):
            mensagem = minha_mensagem(param)
            self.form.set_data(
                StdClass(
                    subject=_com_prefixo("FWD: ", mensagem.subject),
                    message=_citada(mensagem, _t("Forwarded message")),
                )
            )

    def on_send(self, param: Any = None) -> None:
        self.form.validate()
        dados = self.form.get_data()
        destinos = _destinos(dados.system_user_to_id)
        with TTransaction.open("communication"):
            conferir_cota(dos_envios(dados.attachments) + tamanho(dados.message) * len(destinos))
            anexos = None
            for posicao, destino in enumerate(destinos):
                mensagem = SystemMessage.create(
                    {
                        "system_user_id": usuario_da_sessao(),
                        "system_user_to_id": destino,
                        "subject": dados.subject,
                        "message": dados.message,
                        "dt_message": agora_texto(),
                        "checked": "N",
                        "removed": "N",
                        "viewed": "N",
                        "attachments": anexos,
                    }
                )
                if posicao == 0:  # cada arquivo enviado só entra uma vez: as outras apontam para ele
                    self.save_files_by_comma(mensagem, dados, "attachments", _PASTA)
                    anexos = mensagem.attachments
        TToast.show("success", _t("Message sent successfully"))
        TScript.create("reload_shell")
        TWindow.close_window()


def _destinos(escolhidos: Any) -> list[int]:
    """Cada pessoa uma vez, e só quem se pode alcançar."""
    ids = {codigo_do_pedido({"id": id}) for id in escolhidos or ()}
    maximo = maximo_de_destinatarios()
    if maximo and len(ids) > maximo:
        raise NucleoError(_t("A message goes to at most ^1 people", maximo))
    conferir_alcance(ids)
    return sorted(ids)


def _com_prefixo(prefixo: str, assunto: Any) -> str:
    texto = str(assunto or "")
    return (texto if texto.startswith(prefixo) else prefixo + texto)[:200]


def _citada(mensagem: SystemMessage, titulo: str) -> str:
    de, para = mensagem.get_user_from(), mensagem.get_user_to()
    linhas = (
        (_t("From"), de.name if de else ""),
        (_t("Date"), data_e_hora(mensagem.dt_message)),
        (_t("Subject"), mensagem.subject),
        (_t("To"), para.name if para else ""),
    )
    cabeca = "<br>".join(f"{escape(rotulo)}: {escape(str(valor or ''))}" for rotulo, valor in linhas)
    return f"<p>---------- {escape(titulo)} ----------<br>{cabeca}</p>{mensagem.message or ''}"
