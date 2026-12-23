"""Uma página da wiki, para ler.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.communication.conteudo import etiquetas, so_dos_meus_grupos
from app.lib.control.communication.pecas import TextoRico
from app.lib.util.ApplicationTranslator import _t
from app.model.apoio import codigo_do_pedido
from app.model.communication.pages.SystemWikiPage import SystemWikiPage
from app.model.communication.pages.SystemWikiShareGroup import SystemWikiShareGroup
from nucleo.control import TAction, TPage
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.excecoes import NaoEncontradoError
from nucleo.core.permissao import abre_por_link
from nucleo.database import TCriteria, TFilter, TRepository, TTransaction
from nucleo.widget.base import TElement
from nucleo.widget.container import TPanelGroup


class SystemWikiView(TPage):
    @abre_por_link
    def on_load(self, param: Any) -> None:
        with TTransaction.open("communication"):
            pagina = _que_posso_ver(codigo_do_pedido(param, "key"))
            autor, tags = pagina.get_author(), etiquetas(pagina.get_tags())
        self.set_page_title(str(pagina.title))
        painel = TPanelGroup(pagina.title)
        if AdiantiCoreApplication.pode_executar("SystemWikiForm", "on_edit"):
            editar = TAction(["SystemWikiForm", "on_edit"], {"key": pagina.id})
            painel.add_header_action_link(_t("Edit"), editar, "far:edit")
        if AdiantiCoreApplication.pode_executar("SystemWikiSearchList", "on_reload"):
            buscar = TAction(["SystemWikiSearchList", "on_reload"])
            painel.add_header_action_link(_t("Search pages"), buscar, "fas:search")
        creditos = [
            _t("Created by ^1", autor.name if autor else _t("Removed user")),
            _t("Last modification: ^1", pagina.get_date_updated()),
        ]
        painel.add(
            TElement.tag("p", " · ".join(creditos), {"class": "creditos"}),
            tags,
            TextoRico(pagina.content),
        )
        self.add(painel)


def _que_posso_ver(id: int) -> SystemWikiPage:
    """Quem administra as páginas vê todas. Os outros, as ativas dos seus grupos, mesmo fora da busca."""
    criterio = TCriteria()
    criterio.add(TFilter("id", "=", id, literal=True))
    if not AdiantiCoreApplication.pode_executar("SystemWikiList", "on_reload"):
        criterio.add(so_dos_meus_grupos(SystemWikiShareGroup, "system_wiki_page_id"))
    paginas: list[SystemWikiPage] = TRepository(SystemWikiPage).load(criterio)
    if not paginas:
        raise NaoEncontradoError(_t("Record not found"))
    return paginas[0]
