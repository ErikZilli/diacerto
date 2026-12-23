"""Compartilhar documento.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from app.lib.control.communication.documents.compartilhar import Compartilhar
from app.model.communication.documents.SystemDocumentGroup import SystemDocumentGroup
from app.model.communication.documents.SystemDocumentUser import SystemDocumentUser


class SystemDocumentShareForm(Compartilhar):
    _tipo_do_item = "file"
    _grupo = SystemDocumentGroup
    _pessoa = SystemDocumentUser
    _ligacao = "document_id"
