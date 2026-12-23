"""Cadastro de uma página da wiki.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.communication.conteudo import CadastroDeConteudo, sim_nao
from app.lib.util.ApplicationTranslator import _t
from app.model.communication.pages.SystemWikiShareGroup import SystemWikiShareGroup
from app.model.communication.pages.SystemWikiTag import SystemWikiTag
from nucleo.control import TAction
from nucleo.widget.form import TLabel
from nucleo.widget.util import TActionLink


class SystemWikiForm(CadastroDeConteudo):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._abrir_conteudo(
            "SystemWikiPage",
            "SystemWikiList",
            _t("Page"),
            SystemWikiShareGroup,
            SystemWikiTag,
            "system_wiki_page_id",
        )
        self.form.add_fields([TLabel(_t("Searchable"))], [TLabel(_t("Active"))])
        self.form.add_fields([sim_nao("searchable", _t("Searchable"))], [sim_nao("active", _t("Active"))])
        ligar = TActionLink(
            _t("Add wiki link"), TAction(["SystemWikiPagePicker", "on_show"]), icon="fas:link"
        )
        self.form.add_fields([ligar])
        self._fechar_conteudo()
