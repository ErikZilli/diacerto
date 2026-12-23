"""Uma mensagem aberta, com as pastas ao lado.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.communication.messages.pastas import (
    coluna_das_pastas,
    da_conversa,
    minha_mensagem,
    pasta_da_mensagem,
)
from app.lib.control.communication.pecas import TextoRico, duas_colunas, ficha
from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemUser import SystemUser
from app.model.apoio import eh_o_usuario_da_sessao, onde, transacao
from app.model.communication.messages.SystemMessage import SystemMessage
from nucleo.control import TAction, TPage
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.arquivos import nome_do_anexo, url_do_anexo
from nucleo.core.contexto import requisicao_atual
from nucleo.database import TTransaction
from nucleo.widget.base import TElement, TScript
from nucleo.widget.container import TPanelGroup


class SystemMessageFormView(TPage):
    def on_view(self, param: Any) -> None:
        self.set_page_title(_t("Message"))
        with TTransaction.open("communication"):
            mensagem = minha_mensagem(param)
            de, para = mensagem.get_user_from(), _nomes(mensagem.get_recipient_ids())
            a_todos = len(da_conversa(mensagem)) > 1
            recebida = eh_o_usuario_da_sessao(mensagem.system_user_to_id)
            # um link de outro site só pode ler: abrir por ele não marca como vista
            if recebida and mensagem.viewed != "Y" and not requisicao_atual().from_url:
                mensagem.viewed = "Y"
                mensagem.store()
                TScript.create("reload_shell")
        removido = _t("Removed user")
        painel = TPanelGroup(mensagem.subject)
        self._acoes(painel, mensagem, recebida, a_todos)
        painel.add(
            ficha(
                (_t("From"), de.name if de else removido),
                (_t("To"), para or removido),
                (_t("Date"), mensagem.get_date()),
            ),
            TextoRico(mensagem.message),
        )
        if anexos := _anexos(mensagem):
            painel.add(ficha((_t("Attachments"), anexos)))
        self.add(duas_colunas(coluna_das_pastas(pasta_da_mensagem(mensagem)), painel, principal_antes=True))

    def _acoes(self, painel: TPanelGroup, mensagem: SystemMessage, recebida: bool, a_todos: bool) -> None:
        chave = {"id": mensagem.id}
        painel.add_header_action_link(
            _t("Reply"), TAction(["SystemMessageForm", "on_reply"], chave), "fas:reply"
        )
        if a_todos:
            painel.add_header_action_link(
                _t("Reply all"), TAction(["SystemMessageForm", "on_reply_all"], chave), "fas:reply-all"
            )
        painel.add_header_action_link(
            _t("Forward"), TAction(["SystemMessageForm", "on_forward"], chave), "fas:share"
        )
        if not recebida:
            return
        painel.add_header_action_link(
            _t("Tags"), TAction(["SystemMessageTagForm", "on_edit"], chave), "fas:tag"
        )
        if mensagem.removed == "Y":
            botoes = [("Undelete", "on_undelete", "far:envelope-open")]
        elif mensagem.checked == "Y":
            botoes = [
                ("Move to inbox", "on_uncheck", "far:envelope-open"),
                ("Delete", "on_delete", "far:trash-can red"),
            ]
        else:
            botoes = [
                ("Archive", "on_check", "fas:box-archive"),
                ("Delete", "on_delete", "far:trash-can red"),
            ]
        for rotulo, metodo, icone in botoes:
            acao = TAction([self, metodo], chave)
            acao.set_post()
            painel.add_header_action_link(_t(rotulo), acao, icone)

    def on_check(self, param: Any) -> None:
        self._mudar(param, checked="Y")

    def on_uncheck(self, param: Any) -> None:
        self._mudar(param, checked="N")

    def on_delete(self, param: Any) -> None:
        self._mudar(param, removed="Y")

    def on_undelete(self, param: Any) -> None:
        self._mudar(param, removed="N")

    @staticmethod
    def _mudar(param: Any, **valores: str) -> None:
        """Só o destinatário. Volta para a pasta em que a mensagem estava."""
        with TTransaction.open("communication"):
            mensagem = minha_mensagem(param, so_recebida=True)
            pasta = pasta_da_mensagem(mensagem)
            mensagem.from_array(valores)
            mensagem.store()
        TScript.create("reload_shell")
        AdiantiCoreApplication.load_page("SystemMessageList", f"filter_{pasta}")


def _nomes(ids: list[int]) -> str:
    with transacao("permission"):
        return ", ".join(str(pessoa.name) for pessoa in onde(SystemUser, id=ids).order_by("name").load())


def _anexos(mensagem: SystemMessage) -> TElement | None:
    lista = TElement.tag("ul", None, {"class": "lista-de-links"})
    for caminho in filter(None, str(mensagem.attachments or "").split(",")):
        if url := url_do_anexo(caminho):
            link = TElement.tag("a", nome_do_anexo(caminho), {"href": url, "class": "link"})
            lista.add(TElement.tag("li", link))
    return lista if lista.get_children() else None
