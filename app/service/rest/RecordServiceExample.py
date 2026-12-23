"""Exemplo de cadastro por REST: as unidades da própria pessoa.

Para fazer o seu, copie este arquivo e troque banco, modelo e colunas. Ele só atende quem tem o programa:
cadastre `RecordServiceExample` em Programas e dê a um grupo.

    GET    /rest?class=RecordServiceExample          lista
    GET    /rest?class=RecordServiceExample&id=1     uma
    POST   /rest?class=RecordServiceExample          cria com o JSON do corpo
    PUT    /rest?class=RecordServiceExample&id=1     altera
    DELETE /rest?class=RecordServiceExample&id=1     apaga

ATENÇÃO, ao fazer o seu: sem `get_scope`, quem tem o programa lê e muda a tabela inteira, de todas as unidades
e pessoas. Diga nele o que cada um alcança.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemUnit import SystemUnit
from app.model.admin.SystemUserUnit import SystemUserUnit
from app.model.apoio import usuario_da_sessao
from app.model.ligacoes import apagar
from app.service.log.acesso import quem_personifica
from nucleo.core.excecoes import PermissaoNegadaError
from nucleo.database import TFilter
from nucleo.registry import TSession
from nucleo.service import AdiantiRecordService


class RecordServiceExample(AdiantiRecordService):
    DATABASE = "permission"
    ACTIVE_RECORD = SystemUnit
    # sem connection_name: o que não está aqui não aparece, não filtra e não grava
    ATTRIBUTES = ("id", "name", "custom_code")

    def get_scope(self) -> TFilter:
        """As unidades da pessoa. Não atende quem está usando a conta de outra: o gestor mudaria, em nome
        dela, uma unidade que não é dele."""
        if quem_personifica():
            raise PermissaoNegadaError(_t("Permission denied"))
        return TFilter("id", "in", TSession.get_value("userunitids") or [0], literal=True)

    def on_create(self, record: Any) -> None:
        """Quem cria entra na unidade. Senão, não a veria mais."""
        SystemUserUnit.create({"system_unit_id": record.id, "system_user_id": usuario_da_sessao()})

    def on_before_remove(self, record: Any) -> None:
        """Sai dela quem apaga. Com mais alguém dentro, o banco recusa e nada muda."""
        apagar(SystemUserUnit, system_unit_id=record.id, system_user_id=usuario_da_sessao())
