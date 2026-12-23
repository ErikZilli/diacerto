"""Cria o banco do exemplo com os mesmos 603 clientes de `exemplos/servidor-falso/servidor.ts`."""

from __future__ import annotations

import os
import unicodedata
from pathlib import Path

from exemplos.vitrine.dados_vitrine import criar_tabelas_e_dados
from exemplos.vitrine.model.Cliente import PACOTES, Cliente
from nucleo.database import TConnection, TTransaction

TOTAL = 603
_TABELA = """
CREATE TABLE cliente (
    id INTEGER PRIMARY KEY, nome TEXT NOT NULL, email TEXT NOT NULL, fone TEXT, cadastro TEXT, pacote TEXT,
    porte TEXT, pagamento TEXT, proxima TEXT, valor INTEGER, status TEXT, obs TEXT
)"""
_TOPO = (
    ("Tatiana Esteves", "completo", "pequeno", "pix", "2027-01-22", "ativo"),
    ("Júlia Barros", "essencial", "pequeno", "boleto", "2027-01-22", "ativo"),
    ("César Goulart", "essencial", "pequeno", "pix", "2026-12-28", "triagem"),
    ("Karina Werner", "essencial", "pequeno", "pix", "2026-12-28", "triagem"),
    ("Gabriela Teixeira", "exclusivo", "grande", "pix", "2026-12-28", "triagem"),
    ("Valéria Uchoa", "essencial", "grande", "cartao", "2027-12-19", "ativo"),
    ("Bianca Uchoa", "essencial", "pequeno", "cartao", "2027-01-19", "ativo"),
    ("André Medeiros", "exclusivo", "pequeno", "pix", "2026-12-28", "triagem"),
    ("Beatriz Nogueira", "completo", "pequeno", "pix", "2026-12-28", "triagem"),
    ("Wagner Iglesias", "essencial", "grande", "pix", "2027-12-17", "ativo"),
)
_NOMES = (
    "Ana Bruno Carla Daniel Elisa Fábio Hugo Isabela João Leandro Mariana Nelson Olívia Paulo Sérgio "
    "Vitor Yasmin"
).split()
_SOBRENOMES = (
    "Albuquerque Cardoso Dias Farias Hoffmann Junqueira Klein Lopes Novaes Pacheco Queiroz Ramos Salvador "
    "Vieira Xavier Zanella"
).split()
_MEIOS = ("pix", "pix", "cartao", "boleto")
_ESTADOS = ("ativo", "ativo", "ativo", "ativo", "atraso", "suspenso", "cancelado")


def _cliente(id: int) -> dict[str, object]:
    if id == 327:
        dados = ("Marina Couto", "completo", "pequeno", "pix", "2026-12-23", "ativo")
    elif TOTAL - id < len(_TOPO):
        dados = _TOPO[TOTAL - id]
    else:
        dados = (
            f"{_NOMES[id % len(_NOMES)]} {_SOBRENOMES[(id * 7) % len(_SOBRENOMES)]}",
            list(PACOTES)[id % 3],
            "pequeno" if id % 9 else "grande",
            _MEIOS[id % 4],
            f"2027-01-{1 + id % 28:02}",
            _ESTADOS[id % 7],
        )
    nome, pacote, porte, pagamento, proxima, status = dados
    sem_acento = "".join(c for c in unicodedata.normalize("NFD", nome) if not unicodedata.combining(c))
    return {
        "id": id,
        "nome": nome,
        "email": f"{sem_acento.lower().replace(' ', '.')}@exemplo.com.br",
        "fone": f"(48) 90000-{id:04}",
        "cadastro": "2026-05-23" if id == 327 else f"2026-{1 + id % 12:02}-{1 + id % 28:02}",
        "pacote": pacote,
        "porte": porte,
        "pagamento": pagamento,
        "proxima": None if status == "cancelado" else proxima,
        "valor": PACOTES[pacote][1] * (10 if porte == "grande" else 1),
        "status": status,
    }


def preparar(caminho: str | None = None) -> None:
    """Registra o banco "exemplo" e o preenche se ainda não existir. NUCLEO_EXEMPLO_DB troca o arquivo."""
    arquivo = Path(caminho or os.environ.get("NUCLEO_EXEMPLO_DB") or Path(__file__).parent / "vitrine.db")
    TConnection.set_database_info("exemplo", {"type": "sqlite", "name": str(arquivo)})
    with TTransaction.open("exemplo") as conn:
        if not conn.query("SELECT 1 FROM sqlite_master WHERE name = 'cliente'").fetch_all():
            conn.query(_TABELA)
            for id in range(1, TOTAL + 1):
                Cliente.create(_cliente(id))
        if not conn.query("SELECT 1 FROM sqlite_master WHERE name = 'cidade'").fetch_all():
            criar_tabelas_e_dados()
