"""Tabelas e dados fictícios da vitrine, no mesmo banco do exemplo."""

from __future__ import annotations

from datetime import timedelta

from exemplos.vitrine.model.Cidade import Cidade
from exemplos.vitrine.model.Etapa import Etapa
from exemplos.vitrine.model.Negocio import Negocio
from exemplos.vitrine.model.Reserva import Reserva
from exemplos.vitrine.model.Sala import Sala
from exemplos.vitrine.model.Venda import Venda
from nucleo.core.relogio import agora
from nucleo.database import TTransaction

TABELAS = (
    "CREATE TABLE cidade (id INTEGER PRIMARY KEY, nome TEXT NOT NULL, uf TEXT NOT NULL)",
    "CREATE TABLE venda (id INTEGER PRIMARY KEY, uf TEXT, cidade TEXT, cliente TEXT, pacote TEXT, "
    "vendedor TEXT, data TEXT, valor REAL)",
    "CREATE TABLE etapa (id INTEGER PRIMARY KEY, nome TEXT, cor TEXT, ordem INTEGER)",
    "CREATE TABLE negocio (id INTEGER PRIMARY KEY, etapa_id INTEGER, ordem INTEGER, nome TEXT, "
    "interesse TEXT, cor TEXT)",
    "CREATE TABLE sala (id INTEGER PRIMARY KEY, nome TEXT)",
    "CREATE TABLE reserva (id INTEGER PRIMARY KEY, sala_id INTEGER, titulo TEXT, vendedor TEXT, "
    "inicio TEXT, fim TEXT, cor TEXT, tipo TEXT, andamento INTEGER)",
)
CIDADES = (
    *(
        (nome, "SC")
        for nome in ("Araranguá", "Criciúma", "Florianópolis", "Forquilhinha", "Içara", "Joinville")
    ),
    *((nome, "PR") for nome in ("Curitiba", "Londrina", "Maringá")),
    *((nome, "RS") for nome in ("Caxias do Sul", "Porto Alegre", "Torres")),
)
_CLIENTES = "Ana Prado,Bruno Reis,Carla Dias,Daniel Klein,Elisa Ramos,Fábio Lopes,Helena Vieira".split(",")
PACOTES = {"Essencial": 59.9, "Completo": 99.9, "Exclusivo": 179.9}
VENDEDORES = ("Marina", "Otávio", "Renata")
_AULAS = (
    ("Visita ao depósito", "Marina", "#2b6cb0"),
    ("Entrevista", "Otávio", "#1d7f50"),
    ("Reunião de equipe", "Renata", "#b7600b"),
    ("Treinamento", "Otávio", "#7b3fa0"),
)


def criar_tabelas_e_dados() -> None:
    """Uma vez só, dentro de uma transação aberta."""
    conexao = TTransaction.get()
    assert conexao is not None
    for tabela in TABELAS:
        conexao.query(tabela)
    hoje = agora().replace(hour=0, minute=0, second=0, microsecond=0)
    for nome, uf in CIDADES:
        Cidade.create({"nome": nome, "uf": uf})
    for i in range(96):
        cidade, uf = CIDADES[i * 5 % len(CIDADES)]
        pacote = list(PACOTES)[i % 3]
        Venda.create(
            {
                "uf": uf,
                "cidade": cidade,
                "cliente": _CLIENTES[i % 7],
                "pacote": pacote,
                "vendedor": VENDEDORES[i // 2 % 3],
                "data": f"{hoje - timedelta(days=i * 2):%Y-%m-%d}",
                "valor": round(PACOTES[pacote] * (1 + i % 4), 2),
            }
        )
    etapas = (
        ("Contato", "#2b6cb0"),
        ("Visita técnica", "#b7600b"),
        ("Proposta", "#7b3fa0"),
        ("Fechado", "#1d7f50"),
    )
    for ordem, (nome, cor) in enumerate(etapas, 1):
        Etapa.create({"nome": nome, "cor": cor, "ordem": ordem})
    interesses = (
        "Quer visita à noite",
        "Pediu preço para revenda",
        "Indicação de cliente",
        "Voltou depois de um ano",
    )
    for i in range(11):
        etapa = (1, 1, 2, 1, 2, 3, 4, 2, 3, 1, 4)[i]
        dados = {"etapa_id": etapa, "ordem": i, "nome": f"{_CLIENTES[i % 7]}", "cor": etapas[etapa - 1][1]}
        Negocio.create({**dados, "interesse": interesses[i % 4]})
    for nome in ("Sala Mar", "Sala Serra", "Sala Dunas"):
        Sala.create({"nome": nome})
    for dia in range(-28, 57):
        data = hoje + timedelta(days=dia)
        if data.weekday() > 4:
            continue
        titulo, vendedor, cor = _AULAS[(dia + 28) % 4]
        inicio = data + timedelta(hours=8 + (dia + 28) % 9)
        _reservar(1 + dia % 3, titulo, vendedor, inicio, inicio + timedelta(hours=1), cor, "visita", 0)
    obras = (("Pintura", 1, 0, 3, 60), ("Troca do piso", 2, 2, 7, 20), ("Espelhos novos", 3, 5, 9, 0))
    for titulo, sala, comeco, fim, feito in obras:
        dias = (hoje + timedelta(days=comeco), hoje + timedelta(days=fim))
        _reservar(sala, titulo, "Manutenção", *dias, "#2b6cb0", "obra", feito)


def _reservar(
    sala: int, titulo: str, vendedor: str, inicio: object, fim: object, cor: str, tipo: str, andamento: int
) -> None:
    Reserva.create(
        {
            "sala_id": sala,
            "titulo": titulo,
            "vendedor": vendedor,
            "inicio": f"{inicio:%Y-%m-%d %H:%M:%S}",
            "fim": f"{fim:%Y-%m-%d %H:%M:%S}",
            "cor": cor,
            "tipo": tipo,
            "andamento": andamento,
        }
    )
