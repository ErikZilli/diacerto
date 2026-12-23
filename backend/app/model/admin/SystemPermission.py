"""Permissão do usuário da sessão sobre um programa.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from nucleo.core.permissao import permissao_da_sessao

# telas de qualquer pessoa que entrou. Não são programas: não aparecem no cadastro nem se dão a um grupo
DE_QUEM_ENTROU = ("EmptyPage", "SearchBox", "SystemPermissionController", "SystemThemeController")


class SystemPermission:
    @staticmethod
    def check_permission(class_name: str, method: str = "") -> bool:
        """A regra é a mesma do engine: programas da sessão, classes públicas e métodos negados por papel."""
        return permissao_da_sessao(class_name, method)
