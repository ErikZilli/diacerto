"""Notícias dos grupos da pessoa, com curtidas e comentários.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.communication.conteudo import etiquetas
from app.lib.control.communication.pecas import TextoRico
from app.lib.control.communication.posts.acesso import noticia_que_vejo, noticias_que_vejo
from app.lib.util.ApplicationTranslator import _t
from app.model.apoio import codigo_do_pedido, onde, usuario_da_sessao
from app.model.communication.posts.SystemPost import SystemPost
from app.model.communication.posts.SystemPostLike import SystemPostLike
from app.service.system.SystemPhotoService import SystemPhotoService
from nucleo.base import AdiantiStandardCollectionTrait
from nucleo.control import TAction, TPage
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.database import TTransaction
from nucleo.widget.base import TElement
from nucleo.widget.datagrid import TPageNavigation
from nucleo.widget.util import TCardView

_POR_PAGINA = 30


class SystemPostFeedView(AdiantiStandardCollectionTrait, TPage):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title(_t("Posts"))
        self.set_database("communication")
        self.set_active_record("SystemPost")
        self.set_default_order("id", "desc")
        self.set_limit(_POR_PAGINA)
        self.set_criteria(noticias_que_vejo())

        cartoes = TCardView()
        cartoes.set_item_width("100%")
        cartoes.set_use_button()
        cartoes.set_item_database("communication")
        cartoes.set_title_attribute("title")
        cartoes.set_item_template_callback(self._noticia)
        curtir = TAction([self, "on_like"], {"key": "{id}", "static": "1"})
        curtir.set_post()
        cartoes.add_action(curtir, _t("Like"), "far:thumbs-up", _nao_curti)
        cartoes.add_action(curtir, _t("Unlike"), "fas:thumbs-up blue", SystemPost.get_liked)
        comentar = TAction(["SystemPostCommentList", "on_reload"], {"system_post_id": "{id}"})
        cartoes.add_action(comentar, _t("Comments"), "far:comment-dots")
        self.set_collection_object(cartoes)
        self.page_navigation = TPageNavigation()
        self.page_navigation.enable_counters()
        self.page_navigation.set_action(TAction([self, "on_reload"]))
        coluna = TElement.tag("div", None, {"class": "coluna-de-leitura"})
        coluna.add(cartoes, self.page_navigation)
        self.add(coluna)

    @staticmethod
    def _noticia(post: SystemPost) -> TElement:
        autor = post.get_author()
        caixa = TElement.tag("div", None, {"class": "noticia"})
        caixa.add(
            TElement.tag(
                "p",
                [
                    SystemPhotoService.get_image(autor.id if autor else None),
                    f"{autor.name if autor else _t('Removed user')} · {post.get_date()}",
                ],
                {"class": "creditos"},
            ),
            etiquetas(post.get_tags()),
            TextoRico(post.content),
            TElement.tag(
                "small",
                " · ".join(
                    (_t("Likes: ^1", post.get_count_likes()), _t("Comments: ^1", post.get_count_comments()))
                ),
            ),
        )
        return caixa

    @staticmethod
    def on_like(param: Any) -> None:
        """Curte, ou tira a curtida."""
        with TTransaction.open("communication"):
            post = noticia_que_vejo(codigo_do_pedido(param, "key"))
            minha = {"system_post_id": post.id, "system_user_id": usuario_da_sessao()}
            if not onde(SystemPostLike, **minha).delete():
                SystemPostLike.create(minha)
        AdiantiCoreApplication.reload()


def _nao_curti(post: SystemPost) -> bool:
    return not post.get_liked()
