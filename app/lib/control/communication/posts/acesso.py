"""Quem pode ver uma notícia.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from app.lib.control.communication.conteudo import so_dos_meus_grupos
from app.lib.util.ApplicationTranslator import _t
from app.model.communication.posts.SystemPost import SystemPost
from app.model.communication.posts.SystemPostShareGroup import SystemPostShareGroup
from nucleo.core.excecoes import NaoEncontradoError
from nucleo.database import TCriteria, TFilter, TRepository


def noticias_que_vejo() -> TCriteria:
    return so_dos_meus_grupos(SystemPostShareGroup, "system_post_id")


def noticia_que_vejo(id: int) -> SystemPost:
    """Usa a transação atual. A que não é da pessoa responde o mesmo que uma que não existe."""
    criterio = noticias_que_vejo()
    criterio.add(TFilter("id", "=", id, literal=True))
    achadas: list[SystemPost] = TRepository(SystemPost).load(criterio)
    if not achadas:
        raise NaoEncontradoError(_t("Record not found"))
    return achadas[0]
