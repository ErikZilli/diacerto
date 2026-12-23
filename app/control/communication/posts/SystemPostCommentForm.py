"""Escreve um comentário em uma notícia.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.communication.pecas import empilhar
from app.lib.control.communication.posts.acesso import noticia_que_vejo
from app.lib.util.ApplicationTranslator import _t
from app.model.apoio import codigo_do_pedido, usuario_da_sessao
from app.model.communication.posts.SystemPostComment import SystemPostComment
from nucleo.control import TAction, TPage
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.database import TTransaction
from nucleo.validator import TRequiredValidator
from nucleo.widget.dialog import TToast
from nucleo.widget.form import THidden, TText
from nucleo.wrapper import BootstrapFormBuilder


class SystemPostCommentForm(TPage):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_target_container("adianti_right_panel")
        self.set_page_title(_t("Comment"))
        noticia = THidden("system_post_id")
        noticia.set_value((param or {}).get("system_post_id"))
        comentario = TText("comment")
        comentario.set_size("100%", 140)
        comentario.add_validation(_t("Comment"), TRequiredValidator())
        self.form = BootstrapFormBuilder("form_comment_post")
        self.form.add_fields([noticia])
        empilhar(self.form, _t("Comment"), comentario)
        salvar = self.form.add_action(_t("Save"), TAction([self, "on_save"], {"static": "1"}), "far:comment")
        salvar.add_style_class("btn-primary")
        self.add(self.form)

    def on_show(self, param: Any = None) -> None:
        """Formulário em branco."""

    def on_save(self, param: Any = None) -> None:
        self.form.validate()
        dados = self.form.get_data()
        with TTransaction.open("communication"):
            post = noticia_que_vejo(codigo_do_pedido(param, "system_post_id"))
            SystemPostComment.create(
                {"system_post_id": post.id, "system_user_id": usuario_da_sessao(), "comment": dados.comment}
            )
        TToast.show("success", _t("Record saved"))
        AdiantiCoreApplication.load_page("SystemPostFeedView", "on_reload")
