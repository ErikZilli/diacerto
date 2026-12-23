"""Onde continua a numeração de pessoas, grupos, unidades e papéis: acima de todo código já usado.

Escrito por Erik Zilli em 2026: não existe na origem.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from nucleo.database import TTransaction
from nucleo.database.driver import Connection

TABELAS = ("system_users", "system_group", "system_unit", "system_role")
# Onde o código aparece fora do banco de permissões. Sem chave estrangeira, ele fica depois da exclusão.
_USOS: dict[str, dict[str, tuple[tuple[str, ...], ...]]] = {
    "communication": {
        "system_users": (
            ("system_notification", "system_user_id", "system_user_to_id"),
            ("system_message", "system_user_id", "system_user_to_id"),
            ("system_folder", "system_user_id"),
            ("system_folder_user", "system_user_id"),
            ("system_folder_bookmark", "system_user_id"),
            ("system_document", "system_user_id"),
            ("system_document_user", "system_user_id"),
            ("system_document_bookmark", "system_user_id"),
            ("system_post", "system_user_id", "updated_by"),
            ("system_post_comment", "system_user_id"),
            ("system_post_like", "system_user_id"),
            ("system_wiki_page", "system_user_id", "updated_by"),
        ),
        "system_group": (
            ("system_folder_group", "system_group_id"),
            ("system_document_group", "system_group_id"),
            ("system_post_share_group", "system_group_id"),
            ("system_wiki_share_group", "system_group_id"),
        ),
    },
    "log": {"system_users": (("system_auth_log", "system_user_id", "by_user_id"),)},
}


def _maior(valores: Iterable[Any]) -> int:
    return max((int(valor) for valor in valores if str(valor or "").isdecimal()), default=0)


def _maiores() -> dict[str, int]:
    """O maior código de cada tabela que os outros dois bancos ainda citam."""
    maiores: dict[str, int] = dict.fromkeys(TABELAS, 0)
    for banco, tabelas in _USOS.items():
        with TTransaction.open(banco) as conn:
            TTransaction.set_logger(None)
            for tabela, lugares in tabelas.items():
                for lugar, *colunas in lugares:
                    for coluna in colunas:
                        achado = conn.query(f"SELECT MAX({coluna}) AS maior FROM {lugar}").fetch_all()
                        maiores[tabela] = max(maiores[tabela], _maior([achado[0]["maior"]]))
            if banco == "log":  # quem foi excluído sem deixar nada na Comunicação ainda está aqui
                sql = "SELECT DISTINCT pkvalue FROM system_change_log WHERE tablename = ?"
                for tabela in TABELAS:
                    usados = _maior(linha["pkvalue"] for linha in conn.prepare(sql).execute([tabela]))
                    maiores[tabela] = max(maiores[tabela], usados)
    return maiores


def continuar_numeracao() -> None:
    """Depois das migrações dos três bancos. Só anda para a frente: repetir não muda nada."""
    citados = _maiores()
    with TTransaction.open("permission") as conn:
        TTransaction.set_logger(None)
        for tabela in TABELAS:
            [linha] = conn.query(f"SELECT MAX(id) AS maior FROM {tabela}").fetch_all()
            maior = max(citados[tabela], int(linha["maior"] or 0))
            if maior:
                _pular(conn, tabela, maior)


def _pular(conn: Connection, tabela: str, maior: int) -> None:
    if conn.driver == "pgsql":
        [linha] = conn.query(f"SELECT pg_get_serial_sequence('{tabela}', 'id') AS nome").fetch_all()
        nome = linha["nome"]
        conn.query(f"SELECT setval('{nome}', GREATEST({maior}, (SELECT last_value FROM {nome})))")
        return
    [linha] = conn.query(f"SELECT COUNT(*) AS total FROM sqlite_sequence WHERE name = '{tabela}'").fetch_all()
    if linha["total"]:
        conn.query(f"UPDATE sqlite_sequence SET seq = {maior} WHERE name = '{tabela}' AND seq < {maior}")
    else:
        conn.query(f"INSERT INTO sqlite_sequence (name, seq) VALUES ('{tabela}', {maior})")
