"""Busca nas páginas da wiki compartilhadas com os grupos da pessoa.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.communication.conteudo import SemExclusao, so_dos_meus_grupos
from app.lib.control.communication.pecas import com_resumo
from app.lib.control.lista import ListaDoTemplate
from app.lib.util.ApplicationTranslator import _t
from app.model.communication.pages.SystemWikiShareGroup import SystemWikiShareGroup
from nucleo.control import TAction
from nucleo.database import TExpression, TFilter
from nucleo.widget.form import TEntry


class SystemWikiSearchList(SemExclusao, ListaDoTemplate):
    _busca_rapida = "search"

    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar("communication", "SystemWikiPage", _t("Search pages"), "title")
        criterio = so_dos_meus_grupos(SystemWikiShareGroup, "system_wiki_page_id")
        criterio.add(TFilter("searchable", "=", "Y"))
        self.set_criteria(criterio)
        self._filtro(_t("Search"), TEntry("search"), coluna="title")
        self.add_filter_field("content", self._parecido, "search", None, TExpression.OR_OPERATOR)
        self._coluna("title", _t("Page"), transformador=self._resultado)
        self._montar()

    @staticmethod
    def _resultado(valor: Any, pagina: Any) -> Any:
        return com_resumo(
            valor, pagina.content, 200, TAction(["SystemWikiView", "on_load"], {"key": pagina.id})
        )
