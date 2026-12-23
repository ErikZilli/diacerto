"""Quanto cada pessoa ocupa e manda na Comunicação, e os limites de `[communication]` em `application.toml`.

Escrito por Erik Zilli em 2026: não existe na origem.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import timedelta
from pathlib import Path
from typing import Any

from app.lib.util.ApplicationTranslator import _t
from app.model.apoio import onde, usuario_da_sessao
from app.model.communication.alcance import administra
from app.model.communication.documents.SystemDocument import SystemDocument
from nucleo.core import AdiantiApplicationConfig
from nucleo.core.arquivos import nome_do_anexo, tamanho_do_envio
from nucleo.core.excecoes import NucleoError
from nucleo.core.relogio import agora
from nucleo.database import TTransaction

_MB = 1024 * 1024


def _opcao(nome: str) -> int:
    return int(AdiantiApplicationConfig.get().get("communication", {}).get(nome) or 0)


def maximo_de_destinatarios() -> int:
    """Zero: sem limite."""
    return _opcao("max_recipients")


def tamanho(texto: Any) -> int:
    return len(str(texto or "").encode())


def dos_envios(campo: Any) -> int:
    """O tamanho do que um `TFile` ou `TMultiFile` mandou e ainda não foi gravado."""
    valores = campo if isinstance(campo, list) else [campo]
    return sum(tamanho_do_envio(valor.get("upload_id")) for valor in valores if isinstance(valor, dict))


def espaco_usado(pessoa: Any) -> int:
    """Em bytes: documentos, também os da lixeira, e anexos das mensagens enviadas. Usa a transação atual.

    O texto da mensagem não conta. O anexo mandado a várias pessoas é um arquivo só e conta uma vez.
    """
    conn = TTransaction.get()
    assert conn is not None
    # no SQLite LENGTH de um texto conta letras; de um BLOB, bytes, como o OCTET_LENGTH do PostgreSQL
    bytes_de = "OCTET_LENGTH({})" if conn.driver == "pgsql" else "LENGTH(CAST({} AS BLOB))"
    soma = " + ".join(f"COALESCE({bytes_de.format(coluna)}, 0)" for coluna in ("content", "description"))
    sql = f"SELECT COALESCE(SUM({soma}), 0) AS total FROM system_document WHERE system_user_id = ?"
    [linha] = conn.prepare(sql).execute([pessoa])
    total = int(linha["total"])
    for documento in onde(SystemDocument, system_user_id=pessoa).load():
        arquivo = documento.get_file()
        total += arquivo.stat().st_size if arquivo is not None else 0
    return total + _dos_anexos(
        linha["attachments"]
        for linha in conn.prepare(
            "SELECT DISTINCT attachments FROM system_message "
            "WHERE system_user_id = ? AND attachments IS NOT NULL"
        ).execute([pessoa])
    )


def _dos_anexos(listas: Iterable[str]) -> int:
    caminhos = {caminho for lista in listas for caminho in lista.split(",") if caminho}
    total = 0
    for caminho in caminhos:
        if nome_do_anexo(caminho) is not None and Path(caminho).is_file():
            total += Path(caminho).stat().st_size
    return total


def conferir_cota(a_mais: int) -> None:
    """Antes de gravar: o arquivo já movido não volta com a transação. O que diminui sempre passa."""
    limite = _opcao("user_quota_mb")
    if limite <= 0 or a_mais <= 0:
        return
    _tomar_a_vez("cota", "system_document")  # envios juntos somariam todos antes de gravar
    if espaco_usado(usuario_da_sessao()) + a_mais > limite * _MB:
        raise NucleoError(_t("There is no room: each person has ^1 MB for documents and attachments", limite))


def conferir_ritmo() -> None:
    """Quantas mensagens a pessoa da sessão mandou na última hora. Para várias pessoas, conta uma vez."""
    maximo, eu = _opcao("max_messages_per_hour"), usuario_da_sessao()
    if maximo <= 0 or administra(eu):
        return
    sql = (
        "SELECT COUNT(DISTINCT COALESCE(sending_id, id)) AS total FROM system_message "
        "WHERE system_user_id = ? AND dt_message > ?"
    )
    if _na_ultima_hora("system_message", sql, eu) >= maximo:
        raise NucleoError(_t("You can send ^1 messages per hour. Wait a little and try again", maximo))


def conferir_ritmo_dos_chamados() -> None:
    """Quantos chamados de suporte a pessoa da sessão abriu na última hora. Vale para todos."""
    maximo = _opcao("max_tickets_per_hour")
    if maximo <= 0:
        return
    sql = "SELECT COUNT(*) AS total FROM system_mail_outbox WHERE system_user_id = ? AND created_at > ?"
    if _na_ultima_hora("system_mail_outbox", sql, usuario_da_sessao()) >= maximo:
        raise NucleoError(_t("You can open ^1 tickets per hour. Wait a little and try again", maximo))


def _na_ultima_hora(tabela: str, sql: str, pessoa: Any) -> int:
    _tomar_a_vez(f"ritmo:{tabela}", tabela)
    conn = TTransaction.get()
    assert conn is not None
    desde = (agora() - timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S")
    [linha] = conn.prepare(sql).execute([pessoa, desde])
    return int(linha["total"])


def _tomar_a_vez(do_que: str, tabela: str) -> None:
    """Até o fim da transação, os outros pedidos da mesma pessoa esperam: juntos, leriam o mesmo total."""
    conn = TTransaction.get()
    assert conn is not None
    if conn.driver == "pgsql":
        trava = conn.prepare("SELECT pg_advisory_xact_lock(hashtext(?))")
        trava.execute([f"{do_que}:{usuario_da_sessao()}"])
    else:
        conn.exec(f"DELETE FROM {tabela} WHERE 1 = 0")  # não apaga nada: no SQLite, gravar é o que toma a vez
