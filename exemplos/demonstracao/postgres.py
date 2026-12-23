"""PostgreSQL embutido (pgserver), com os dados dentro da pasta da demonstração. Só atende este computador.

O `pg_ctl` é chamado direto, e não pelo `get_server` do pgserver, por dois motivos:
- Fechar a janela no X cortava o banco no meio. Aqui ele não fica preso a ela.
- Cortado de outro jeito (o computador desligou), ele se recupera ao abrir. Só que o pgserver espera 10
  segundos e guarda o registro na pasta de dados: o banco confere todos os arquivos dela ao se recuperar, e
  fica 30 segundos esperando por esse, que ele mesmo está usando.
"""

from __future__ import annotations

import logging
import secrets
import socket
import subprocess
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import psycopg

from nucleo.core.excecoes import NucleoError

_ENDERECO = "127.0.0.1"
_ESPERA = 90  # segundos. A recuperação costuma levar um ou dois


def _dados(pasta: Path) -> Path:
    return pasta.resolve() / "postgres"


def _pg_ctl(dados: Path, *argumentos: str) -> None:
    import pgserver

    logging.getLogger("pgserver").setLevel(logging.CRITICAL)  # banco desligado não é erro para mostrar
    solto = getattr(subprocess, "CREATE_NO_WINDOW", 0)  # só existe no Windows
    pgserver.pg_ctl(  # type: ignore[attr-defined]
        list(argumentos), pgdata=dados, timeout=_ESPERA + 10, creationflags=solto
    )


def _ligado(dados: Path) -> bool:
    """O `postmaster.pid` sozinho não prova nada: ele sobra quando o banco é cortado."""
    if not (dados / "postmaster.pid").is_file():
        return False
    try:
        _pg_ctl(dados, "status")
    except subprocess.CalledProcessError:
        return False
    return True


def _ligar(pasta: Path) -> int:
    """Liga, se ainda não estiver, e devolve a porta."""
    dados, registro = _dados(pasta), pasta.resolve() / "postgres.log"
    if not _ligado(dados):
        with socket.socket() as livre:
            livre.bind((_ENDERECO, 0))
            porta = livre.getsockname()[1]
        opcoes = f"-h {_ENDERECO} -p {porta}"
        try:
            _pg_ctl(dados, "-w", "-t", str(_ESPERA), "-l", str(registro), "-o", opcoes, "start")
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            raise NucleoError(f"O PostgreSQL não abriu. O registro está em {registro}") from None
    # em bytes: a terceira linha é o caminho, e o acento dele vem na codificação do Windows
    return int((dados / "postmaster.pid").read_bytes().splitlines()[3])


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
    # segue ligado quando este processo termina, para o servidor da demonstração usar. Quem desliga é `parar`
    porta = _ligar(pasta)
    with psycopg.connect(
        host=_ENDERECO, port=porta, user="postgres", password=senha, dbname="postgres", autocommit=True
    ) as conn:
        existem = {nome for (nome,) in conn.execute("SELECT datname FROM pg_database")}
        for banco in bancos:
            if banco not in existem:
                conn.execute(psycopg.sql.SQL("CREATE DATABASE {}").format(psycopg.sql.Identifier(banco)))
    return {
        banco: {
            "type": "pgsql",
            "host": _ENDERECO,
            "port": porta,
            "user": "postgres",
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
    if not _ligado(dados):
        return
    try:
        _pg_ctl(dados, "-w", "-t", "20", "-m", "fast", "stop")
    except subprocess.CalledProcessError:
        _cortar(dados)


def _cortar(dados: Path) -> None:
    """Ficou preso ao desligar. Encerra só o banco desta pasta: ao abrir, ele se recupera sozinho."""
    import psutil  # vem com o pgserver

    try:
        banco = psutil.Process(int((dados / "postmaster.pid").read_bytes().split()[0]))
        argumentos = banco.cmdline()
        pasta = argumentos[argumentos.index("-D") + 1]
        if not banco.name().startswith("postgres") or Path(pasta) != dados:
            return  # o número já é de outro programa
        processos = [*banco.children(recursive=True), banco]
        for processo in processos:
            processo.kill()
    except (FileNotFoundError, ValueError, IndexError, psutil.NoSuchProcess):
        return  # terminou enquanto isso
    psutil.wait_procs(processos, timeout=20)
