"""Exemplo de cadastro por REST: as unidades.

Para fazer o seu, copie este arquivo e troque banco, modelo e colunas. Ele só atende quem tem o programa:
cadastre `RecordServiceExample` em Programas e dê a um grupo.

    GET    /rest?class=RecordServiceExample          lista
    GET    /rest?class=RecordServiceExample&id=1     uma
    POST   /rest?class=RecordServiceExample          cria com o JSON do corpo
    PUT    /rest?class=RecordServiceExample&id=1     altera
    DELETE /rest?class=RecordServiceExample&id=1     apaga

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from app.model.admin.SystemUnit import SystemUnit
from nucleo.service import AdiantiRecordService


class RecordServiceExample(AdiantiRecordService):
    DATABASE = "permission"
    ACTIVE_RECORD = SystemUnit
    # sem connection_name: o que não está aqui não aparece, não filtra e não grava
    ATTRIBUTES = ("id", "name", "custom_code")
