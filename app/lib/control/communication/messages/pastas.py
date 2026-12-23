"""As pastas da caixa de mensagens e a coluna que as mostra.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.communication.pecas import lista_de_links
from app.lib.util.ApplicationTranslator import _t
from app.model.apoio import codigo_do_pedido, eh_o_usuario_da_sessao, onde, usuario_da_sessao
from app.model.communication.messages.SystemMessage import SystemMessage
from app.model.communication.messages.SystemMessageTag import SystemMessageTag
from nucleo.control import TAction
from nucleo.core.excecoes import NaoEncontradoError
from nucleo.database import TCriteria, TFilter, TTransaction
from nucleo.widget.base import TElement
from nucleo.widget.container import TPanelGroup
from nucleo.widget.util import TActionLink

_PASTAS = (
    ("inbox", "Inbox", "fas:inbox"),
    ("sent", "Sent", "far:paper-plane"),
    ("archived", "Archived", "fas:box-archive"),
    ("trash", "Trash", "far:trash-can"),
)


def criterio_da_pasta(pasta: str, marcador: str | None = None) -> TCriteria:
    """Só mensagens da pessoa da sessão. Arquivar e excluir são do destinatário: não mexem nas enviadas."""
    criterio, eu = TCriteria(), usuario_da_sessao()
    if pasta == "sent":
        criterio.add(TFilter("system_user_id", "=", eu))
        return criterio
    criterio.add(TFilter("system_user_to_id", "=", eu))
    criterio.add(TFilter("removed", "=" if pasta == "trash" else "<>", "Y"))
    if pasta in ("inbox", "archived"):
        criterio.add(TFilter("checked", "=" if pasta == "archived" else "<>", "Y"))
    if pasta == "tag":
        with TTransaction.open("communication"):
            ids = [linha.system_message_id for linha in onde(SystemMessageTag, tag=marcador).load()]
        criterio.add(TFilter("id", "IN", ids))
    return criterio


def pasta_da_mensagem(mensagem: SystemMessage) -> str:
    if str(mensagem.system_user_to_id) != str(usuario_da_sessao()):
        return "sent"
    if mensagem.removed == "Y":
        return "trash"
    return "archived" if mensagem.checked == "Y" else "inbox"


def coluna_das_pastas(atual: str, marcador: str | None = None) -> TElement:
    escrever = TActionLink(_t("Compose"), TAction(["SystemMessageForm", "on_clear"]), icon="fas:pen")
    escrever.add_style_class("btn btn-primary")
    contatos = TActionLink(
        _t("Contacts"), TAction(["SystemContactsList", "on_reload"]), icon="far:address-card"
    )
    contatos.add_style_class("btn btn-default")
    pastas = TPanelGroup(_t("Folders"))
    pastas.add(
        escrever,
        contatos,
        lista_de_links(
            (_t(nome), icone, TAction(["SystemMessageList", f"filter_{pasta}"]), pasta == atual)
            for pasta, nome, icone in _PASTAS
        ),
    )
    coluna = TElement.tag("div", None, {"class": "coluna-lateral"})
    coluna.add(pastas)
    with TTransaction.open("communication"):
        marcadores = sorted({linha["tag"] for linha in SystemMessageTag.get_tag_list()})
    if marcadores:
        painel = TPanelGroup(_t("Tags"))
        painel.add(
            lista_de_links(
                (tag, "fas:tag", TAction(["SystemMessageList", "filter_tag"], {"tag": tag}), tag == marcador)
                for tag in marcadores
            )
        )
        coluna.add(painel)
    return coluna


def minha_mensagem(param: Any, so_recebida: bool = False) -> SystemMessage:
    """Usa a transação atual. Mensagem de outros responde o mesmo que uma que não existe."""
    mensagem: SystemMessage | None = onde(SystemMessage, id=codigo_do_pedido(param)).first()
    eu = str(usuario_da_sessao())
    if mensagem is not None:
        meus = (
            [mensagem.system_user_to_id]
            if so_recebida
            else [mensagem.system_user_to_id, mensagem.system_user_id]
        )
        if eu in map(str, meus):
            return mensagem
    raise NaoEncontradoError(_t("Record not found"))


def da_conversa(mensagem: SystemMessage) -> set[int]:
    """Quem mandou e quem recebeu junto, menos a pessoa da sessão. Só vale para mensagem que ela recebeu."""
    if not eh_o_usuario_da_sessao(mensagem.system_user_to_id):
        return set()
    eu = int(usuario_da_sessao())
    return {mensagem.system_user_id, *mensagem.get_recipient_ids()} - {None, eu}
