"""Cria o banco do exemplo com os mesmos 603 assinantes de `exemplos/servidor-falso/servidor.ts`."""

from __future__ import annotations

import os
import unicodedata
from pathlib import Path

from exemplos.vitrine.dados_vitrine import criar_tabelas_e_dados
from exemplos.vitrine.model.Assinante import PLANOS, Assinante
from nucleo.database import TConnection, TTransaction

TOTAL = 603
_TABELA = """
CREATE TABLE assinante (
    id INTEGER PRIMARY KEY, nome TEXT NOT NULL, email TEXT NOT NULL, fone TEXT, cadastro TEXT, plano TEXT,
    ciclo TEXT, pagamento TEXT, proxima TEXT, valor INTEGER, status TEXT, obs TEXT
)"""
_TOPO = (
    ("Tatiana Esteves", "completo", "mensal", "pix", "2027-01-22", "ativa"),
    ("Júlia Barros", "essencial", "mensal", "boleto", "2027-01-22", "ativa"),
    ("César Goulart", "essencial", "mensal", "pix", "2026-12-28", "teste"),
    ("Karina Werner", "essencial", "mensal", "pix", "2026-12-28", "teste"),
    ("Gabriela Teixeira", "estudio", "anual", "pix", "2026-12-28", "teste"),
    ("Valéria Uchoa", "essencial", "anual", "cartao", "2027-12-19", "ativa"),
    ("Bianca Uchoa", "essencial", "mensal", "cartao", "2027-01-19", "ativa"),
    ("André Medeiros", "estudio", "mensal", "pix", "2026-12-28", "teste"),
    ("Beatriz Nogueira", "completo", "mensal", "pix", "2026-12-28", "teste"),
    ("Wagner Iglesias", "essencial", "anual", "pix", "2027-12-17", "ativa"),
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
_ESTADOS = ("ativa", "ativa", "ativa", "ativa", "atraso", "suspensa", "cancelada")


def _assinante(id: int) -> dict[str, object]:
    if id == 327:
        dados = ("Marina Couto", "completo", "mensal", "pix", "2026-12-23", "ativa")
    elif TOTAL - id < len(_TOPO):
        dados = _TOPO[TOTAL - id]
    else:
        dados = (
            f"{_NOMES[id % len(_NOMES)]} {_SOBRENOMES[(id * 7) % len(_SOBRENOMES)]}",
            list(PLANOS)[id % 3],
            "mensal" if id % 9 else "anual",
            _MEIOS[id % 4],
            f"2027-01-{1 + id % 28:02}",
            _ESTADOS[id % 7],
        )
    nome, plano, ciclo, pagamento, proxima, status = dados
    sem_acento = "".join(c for c in unicodedata.normalize("NFD", nome) if not unicodedata.combining(c))
    return {
        "id": id,
        "nome": nome,
        "email": f"{sem_acento.lower().replace(' ', '.')}@exemplo.com.br",
        "fone": f"(48) 90000-{id:04}",
        "cadastro": "2026-05-23" if id == 327 else f"2026-{1 + id % 12:02}-{1 + id % 28:02}",
        "plano": plano,
        "ciclo": ciclo,
        "pagamento": pagamento,
        "proxima": None if status == "cancelada" else proxima,
        "valor": PLANOS[plano][1] * (10 if ciclo == "anual" else 1),
        "status": status,
    }


def preparar(caminho: str | None = None) -> None:
    """Registra o banco "exemplo" e o preenche se ainda não existir. NUCLEO_EXEMPLO_DB troca o arquivo."""
    arquivo = Path(caminho or os.environ.get("NUCLEO_EXEMPLO_DB") or Path(__file__).parent / "exemplo.db")
    TConnection.set_database_info("exemplo", {"type": "sqlite", "name": str(arquivo)})
    with TTransaction.open("exemplo") as conn:
        if not conn.query("SELECT 1 FROM sqlite_master WHERE name = 'assinante'").fetch_all():
            conn.query(_TABELA)
            for id in range(1, TOTAL + 1):
                Assinante.create(_assinante(id))
        if not conn.query("SELECT 1 FROM sqlite_master WHERE name = 'cidade'").fetch_all():
            criar_tabelas_e_dados()
