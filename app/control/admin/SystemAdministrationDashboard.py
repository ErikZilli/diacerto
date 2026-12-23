"""Painel da administração.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.paineis import barras, grade, numero
from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemGroup import SystemGroup
from app.model.admin.SystemProgram import SystemProgram
from app.model.admin.SystemUnit import SystemUnit
from app.model.admin.SystemUser import SystemUser
from app.model.admin.SystemUserGroup import SystemUserGroup
from app.model.admin.SystemUserUnit import SystemUserUnit
from nucleo.control import TPage
from nucleo.database import TTransaction
from nucleo.widget.chart import TPieChart


class SystemAdministrationDashboard(TPage):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title(_t("Dashboard"))
        with TTransaction.open("permission"):
            numeros = [
                numero(_t("Users"), SystemUser.count(), "fas:user", "#ff851b"),
                numero(_t("Groups"), SystemGroup.count(), "fas:users", "#0073b7"),
                numero(_t("Units"), SystemUnit.count(), "fas:university", "#605ca8"),
                numero(_t("Programs"), SystemProgram.count(), "fas:code", "#00a65a"),
            ]
            por_grupo = _quantos(SystemUserGroup, "system_group_id", SystemGroup)
            por_unidade = _quantos(SystemUserUnit, "system_unit_id", SystemUnit)
        grupos = barras(_t("Users by group"), list(por_grupo), _t("Users"), list(por_grupo.values()))
        unidades = TPieChart()
        unidades.set_title(_t("Users by unit"))
        unidades.set_height(300)
        unidades.set_numeric_mask(0, ",", ".")
        for nome, quantos in por_unidade.items():
            unidades.add_slice(nome, quantos)
        self.add(grade(numeros, [grupos, unidades]))


def _quantos(ligacao: Any, coluna: str, modelo: Any) -> dict[str, int]:
    """Usuários por grupo ou unidade, com o nome. Uma consulta para os nomes, e não uma por linha."""
    nomes = modelo.get_indexed_array("id", "name")
    linhas = ligacao.group_by(coluna).count_by("system_user_id", "count") or []
    quantos = [(getattr(linha, coluna), int(linha.count)) for linha in linhas]
    return {str(nomes.get(id, id)): total for id, total in quantos}
