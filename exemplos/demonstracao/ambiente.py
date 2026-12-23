"""Liga o template aos bancos da pasta da demonstração, sem tocar nos de `app/database`."""

from __future__ import annotations

import os
import secrets
import sys
from pathlib import Path

from app.database.migracoes import BANCOS
from exemplos.demonstracao.postgres import abrir as abrir_postgres
from nucleo.core import AdiantiApplicationConfig
from nucleo.database import TConnection
from partida import aceitar_nomes_antigos, iniciar


def ligar(pasta: Path) -> None:
    """Bancos, chave, anexos, e-mails simulados e erros: tudo dentro de `pasta`."""
    aceitar_nomes_antigos()
    pasta = pasta.resolve()
    pasta.mkdir(parents=True, exist_ok=True)
    sys.path[:] = [os.path.abspath(caminho) for caminho in sys.path]
    os.chdir(pasta)  # os anexos vão para files/ e tmp/, a partir da pasta atual
    chave = pasta / "seed.txt"  # as chaves do 2FA são cifradas com ela: precisa ser a mesma na outra partida
    if not chave.exists():
        chave.write_text(secrets.token_hex(32), "ascii")
    os.environ["PYLAR_SEED"] = chave.read_text("ascii").strip()
    if os.environ.get("PYLAR_DEMO_BANCO") == "postgres":
        bancos = abrir_postgres(pasta, BANCOS)
    else:
        bancos = {nome: {"type": "sqlite", "name": str(pasta / f"{nome}.db")} for nome in BANCOS}
    for nome, dados in bancos.items():
        TConnection.set_database_info(nome, dados)
    iniciar()
    config = AdiantiApplicationConfig.get()
    config["general"].update(
        demo="1",  # entra direto com a senha padrão
        url=os.environ.get("PYLAR_DEMO_URL", ""),  # sem ele não sai link de recuperação de senha
        error_log=str(pasta / "erros.log"),
        mail_dir=str(pasta / "emails"),
        request_log="1",
    )
    config["files"] = {"upload_dir": str(pasta / "anexos"), "output_dir": str(pasta / "saida")}


def ligar_log_de_sql() -> None:
    """Só depois das migrações: ele grava em uma tabela que elas criam."""
    dados = TConnection.get_database_info("permission") or {}
    TConnection.set_database_info("permission", {**dados, "slog": "SystemSqlLogService"})
