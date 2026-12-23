"""Comentários de uma notícia.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.communication.posts.acesso import noticia_que_vejo
from app.lib.util.ApplicationTranslator import _t
from app.model.apoio import codigo_do_pedido, onde
from app.model.communication.posts.SystemPostComment import SystemPostComment
from nucleo.control import TAction, TPage
from nucleo.database import TTransaction
from nucleo.widget.base import TElement
from nucleo.widget.container import TPanelGroup


class SystemPostCommentList(TPage):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_target_container("adianti_right_panel")
        self.set_page_title(_t("Comments"))

    def on_reload(self, param: Any) -> None:
        with TTransaction.open("communication"):
            post = noticia_que_vejo(codigo_do_pedido(param, "system_post_id"))
            comentarios = onde(SystemPostComment, system_post_id=post.id).order_by("id", "desc").load()
            nos = [comentario.get_html_content() for comentario in comentarios]
        painel = TPanelGroup(post.title)
        comentar = TAction(["SystemPostCommentForm", "on_show"], {"system_post_id": post.id})
        painel.add_header_action_link(_t("Comment"), comentar, "far:comment-dots")
        painel.add(*(nos or [TElement.tag("p", _t("No comments yet"), {"class": "creditos"})]))
        self.add(painel)
