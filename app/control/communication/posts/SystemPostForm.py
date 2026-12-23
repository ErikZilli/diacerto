"""Cadastro de uma notícia.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.communication.conteudo import CadastroDeConteudo, sim_nao
from app.lib.control.communication.pecas import empilhar
from app.lib.util.ApplicationTranslator import _t
from app.model.communication.posts.SystemPostShareGroup import SystemPostShareGroup
from app.model.communication.posts.SystemPostTag import SystemPostTag


class SystemPostForm(CadastroDeConteudo):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._abrir_conteudo(
            "SystemPost", "SystemPostList", _t("Post"), SystemPostShareGroup, SystemPostTag, "system_post_id"
        )
        # na origem o cadastro não tem este campo, e a notícia nova não aparece para ninguém
        empilhar(self.form, _t("Active"), sim_nao("active", _t("Active")))
        self._fechar_conteudo()
