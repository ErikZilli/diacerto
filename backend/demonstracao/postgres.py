"""PostgreSQL embutido (pgserver), com os dados dentro da pasta da demonstração. Só atende este computador."""

from __future__ import annotations

import secrets
from collections.abc import Iterable
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import psycopg

from nucleo.core.excecoes import NucleoError


def _dados(pasta: Path) -> Path:
    return pasta.resolve() / "postgres"


def abrir(pasta: Path, bancos: Iterable[str]) -> dict[str, dict[str, Any]]:
    """Liga o servidor, ou usa o que já está ligado nesta pasta, e devolve a configuração de cada banco."""
    try:
        import pgserver
    except ImportError:
        raise NucleoError('Falta o PostgreSQL embutido: python -m pip install -e ".[demo]"') from None
    dados = _dados(pasta)
    arquivo = pasta / "postgres-senha.txt"  # sem senha, qualquer programa deste computador entraria
    if not (dados / "PG_VERSION").exists():
        arquivo.write_text(secrets.token_urlsafe(24), "ascii")
        opcoes = ["-U", "postgres", "--auth=scram-sha-256", "--encoding=utf8", f"--pwfile={arquivo}"]
        pgserver.initdb(opcoes, pgdata=dados)  # type: ignore[attr-defined]
    senha = arquivo.read_text("ascii").strip()
    # sem cleanup: quem prepara termina antes de o servidor da demonstração abrir. Quem desliga é `parar`
    uri = pgserver.get_server(dados, cleanup_mode=None).get_uri()
    with psycopg.connect(uri, password=senha, autocommit=True) as conn:
        existem = {nome for (nome,) in conn.execute("SELECT datname FROM pg_database")}
        for banco in bancos:
            if banco not in existem:
                conn.execute(psycopg.sql.SQL("CREATE DATABASE {}").format(psycopg.sql.Identifier(banco)))
    partes = urlsplit(uri)
    return {
        banco: {
            "type": "pgsql",
            "host": partes.hostname,
            "port": partes.port,
            "user": partes.username,
            "pass": senha,
            "name": banco,
            # ele vem sem a base de fusos: usa o deslocamento de Brasília
            "zone": "<-03>+03",
        }
        for banco in bancos
    }


def parar(pasta: Path) -> None:
    """Desliga só o servidor desta pasta. Já desligado, não faz nada."""
    dados = _dados(pasta)
    if not (dados / "postmaster.pid").is_file():
        return
    import pgserver

    pgserver.pg_ctl(["-w", "-m", "fast", "stop"], pgdata=dados, timeout=60)  # type: ignore[attr-defined]
