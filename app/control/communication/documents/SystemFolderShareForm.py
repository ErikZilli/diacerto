"""Compartilhar pasta. Vale para tudo o que está dentro dela.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from app.lib.control.communication.documents.compartilhar import Compartilhar
from app.model.communication.documents.SystemFolderGroup import SystemFolderGroup
from app.model.communication.documents.SystemFolderUser import SystemFolderUser


class SystemFolderShareForm(Compartilhar):
    _tipo_do_item = "folder"
    _grupo = SystemFolderGroup
    _pessoa = SystemFolderUser
    _ligacao = "system_folder_id"
