"""Ligações entre tabelas, como pessoa e grupo. Só o que mudou é gravado, e o log diz o que mudou.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from app.model.apoio import onde
from nucleo.database import TRecord


def sincronizar(
    ligacao: type[TRecord], dono: Mapping[str, Any], desejadas: Iterable[Mapping[str, Any]]
) -> None:
    """Deixa `dono` só com as linhas desejadas. Ex.: `sincronizar(SystemUserGroup, {"system_user_id": 3},
    [{"system_group_id": 1}, {"system_group_id": 2}])`."""
    faltam: list[dict[str, Any]] = []
    for desejada in map(dict, desejadas):
        if desejada not in faltam:
            faltam.append(desejada)
    colunas = list(faltam[0]) if faltam else []
    for linha in onde(ligacao, **dono).order_by("id").load():
        atual = {coluna: linha[coluna] for coluna in colunas}
        if atual in faltam:
            faltam.remove(atual)
        else:
            linha.delete()
    for nova in faltam:
        ligacao.create({**dono, **nova})


def apagar(ligacao: type[TRecord], **dono: Any) -> None:
    """Uma por uma, passando pelo log."""
    onde(ligacao, **dono).delete(call_object_load=True)
