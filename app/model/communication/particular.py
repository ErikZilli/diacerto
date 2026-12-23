"""Quais tabelas guardam o que uma pessoa escreveu para outra. Uma lista só, para a tela de dados e os logs.

Escrito por Erik Zilli em 2026: não existe na origem.
"""

from __future__ import annotations

import re
from functools import cache

from app.database.migracoes import PASTA


@cache
def tabelas_particulares() -> frozenset[str]:
    """As que as migrações da Comunicação criam. O nome do banco não serve: os três podem ser um só."""
    sql = "".join(arquivo.read_text("utf-8") for arquivo in sorted((PASTA / "communication").glob("*.sql")))
    return frozenset(re.findall(r"CREATE TABLE (\w+)", sql))
