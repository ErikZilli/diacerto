"""Páginas da wiki, para quem administra.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.communication.conteudo import ListaDeConteudo, escolher_sim_nao
from app.lib.control.communication.pecas import com_resumo
from app.lib.control.lista import sim_ou_nao
from app.lib.util.ApplicationTranslator import _t
from nucleo.control import TAction


class SystemWikiList(ListaDeConteudo):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar("communication", "SystemWikiPage", _t("Page management"), "id", "desc")
        self._colunas_do_conteudo(self._titulo)
        self._filtro(_t("Searchable"), escolher_sim_nao("searchable"), "=")
        self._coluna("searchable", _t("Searchable"), "center", 110, some_em=820, transformador=sim_ou_nao)
        self._coluna_ativo()
        self._editar_e_excluir("SystemWikiForm")
        self._montar("SystemWikiForm")

    @staticmethod
    def _titulo(valor: Any, pagina: Any) -> Any:
        return com_resumo(
            valor, pagina.content, 70, TAction(["SystemWikiView", "on_load"], {"key": pagina.id})
        )
