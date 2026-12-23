"""Notícias, para quem administra.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.communication.conteudo import ListaDeConteudo
from app.lib.control.communication.pecas import com_resumo
from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemUser import SystemUser
from app.model.apoio import transacao
from nucleo.widget.form import TCombo, TEntry


class SystemPostList(ListaDeConteudo):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar("communication", "SystemPost", _t("Post management"), "id", "desc")
        self._colunas_do_conteudo(self._titulo)
        self._filtro(_t("Content"), TEntry("content"))
        with transacao("permission"):
            pessoas = {pessoa.id: pessoa.name for pessoa in SystemUser.order_by("name").load()}
        autor = TCombo("system_user_id")
        autor.add_items(pessoas)
        autor.enable_search()
        self._filtro(_t("Created by"), autor, "=")
        self._coluna_ativo()
        self._editar_e_excluir("SystemPostForm")
        self._montar("SystemPostForm")

    @staticmethod
    def _titulo(valor: Any, post: Any) -> Any:
        return com_resumo(valor, post.content, 70)
