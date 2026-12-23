import threading
from pathlib import Path
from typing import Any

import pytest

from nucleo.core.contexto import escopo_requisicao
from nucleo.core.excecoes import BancoError, NucleoError
from nucleo.database import TConnection, TTransaction


def contar() -> int:
    with TTransaction.open("teste") as conn:
        return conn.query("SELECT count(*) FROM t").fetch_column()


@pytest.fixture
def t(banco: dict[str, Any]) -> dict[str, Any]:
    with TTransaction.open("teste") as conn:
        conn.exec("CREATE TABLE t (id INTEGER PRIMARY KEY, nome TEXT)")
    return banco


def test_close_grava_e_rollback_desfaz(t: Any) -> None:
    TTransaction.open("teste").exec("INSERT INTO t VALUES (1, 'a')")
    assert TTransaction.get_database() == "teste"
    assert TTransaction.close() is True
    assert TTransaction.get() is None
    TTransaction.open("teste").exec("INSERT INTO t VALUES (2, 'b')")
    assert TTransaction.rollback() is True
    assert TTransaction.close() is False
    assert contar() == 1


def test_with_desfaz_em_erro(t: Any) -> None:
    with pytest.raises(ZeroDivisionError):
        with TTransaction.open("teste") as conn:
            conn.exec("INSERT INTO t VALUES (1, 'a')")
            raise ZeroDivisionError
    assert TTransaction.get() is None
    assert contar() == 0


def test_with_respeita_rollback_manual(t: Any) -> None:
    with TTransaction.open("teste") as conn:
        conn.exec("INSERT INTO t VALUES (1, 'a')")
        TTransaction.rollback()
    assert contar() == 0


def test_transacoes_aninhadas_sao_independentes(t: Any) -> None:
    with TTransaction.open("teste") as fora:
        with TTransaction.open("teste") as dentro:
            assert TTransaction.get() is dentro
            dentro.exec("INSERT INTO t VALUES (1, 'a')")
        assert TTransaction.get() is fora
        fora.exec("INSERT INTO t VALUES (2, 'b')")
        TTransaction.rollback()
    assert contar() == 1


def test_open_que_falha_nao_derruba_a_de_fora(t: Any) -> None:
    with TTransaction.open("teste") as fora:
        with pytest.raises(NucleoError, match="nao_existe"):
            TTransaction.open("nao_existe")
        assert TTransaction.get() is fora


def test_close_all_e_rollback_all(t: Any) -> None:
    TTransaction.open("teste")
    TTransaction.open("teste")
    TTransaction.close_all()
    assert TTransaction.get() is None
    TTransaction.open("teste")
    TTransaction.open("teste")
    TTransaction.rollback_all()
    assert TTransaction.get() is None


def test_open_fake_grava_na_hora(t: Any) -> None:
    TTransaction.open_fake("teste").exec("INSERT INTO t VALUES (1, 'a')")
    TTransaction.rollback()
    assert contar() == 1


def test_mute_nao_grava(t: Any) -> None:
    TTransaction.mute("teste")
    with TTransaction.open("teste") as conn:
        conn.exec("INSERT INTO t VALUES (1, 'a')")
    with escopo_requisicao():
        assert contar() == 0


def test_transacao_esquecida_e_desfeita_no_fim_da_requisicao(t: Any) -> None:
    with escopo_requisicao():
        TTransaction.open("teste").exec("INSERT INTO t VALUES (1, 'a')")
    assert contar() == 0


def test_cada_thread_tem_a_sua_transacao(t: Any) -> None:
    visto: list[Any] = []
    with TTransaction.open("teste"):
        thread = threading.Thread(target=lambda: visto.append(TTransaction.get()))
        thread.start()
        thread.join()
    assert visto == [None]


def test_log(t: Any, tmp_path: Path) -> None:
    linhas: list[str] = []

    def registrar(mensagem: str) -> None:
        linhas.append(mensagem)
        TTransaction.log("recursiva")

    with pytest.raises(NucleoError):
        TTransaction.set_logger_function(registrar)
    with TTransaction.open("teste"):
        TTransaction.set_logger_function(registrar)
        TTransaction.log("oi")
        TTransaction.dump(tmp_path / "sql.log")
        TTransaction.log("no arquivo")
        TTransaction.set_logger(None)
        TTransaction.log("ninguém ouve")
    assert linhas == ["oi"]
    assert "no arquivo" in (tmp_path / "sql.log").read_text("utf-8")


def test_slog_da_configuracao(t: dict[str, Any], capsys: pytest.CaptureFixture[str]) -> None:
    with TTransaction.open("teste", {**t, "slog": "TLoggerSTD"}):
        TTransaction.log("pela config")
    assert "pela config" in capsys.readouterr().out


def test_uniq_id_e_delimitadores(t: Any) -> None:
    with TTransaction.open("teste"):
        um = TTransaction.get_uniq_id()
        assert um and um == TTransaction.get_uniq_id()
        assert TTransaction.get_enclosing_delimiters() == ('"', '"')
        assert TTransaction.get_database_info()["type"] == t["type"]
    assert TTransaction.get_uniq_id() is None


def test_conexao_parametros_e_leitura(t: Any) -> None:
    with TTransaction.open("teste") as conn:
        conn.prepare("INSERT INTO t VALUES (:id, :nome)").execute({"id": 1, "nome": "50% :id"})
        conn.prepare("INSERT INTO t VALUES (?, ?)").execute([2, "b?"])
        linha = (
            conn.prepare("SELECT nome, '100% :id ?' AS fixo FROM t WHERE id = :id").execute({"id": 1}).fetch()
        )
        assert linha == {"nome": "50% :id", "fixo": "100% :id ?"}
        # número contra coluna de texto e texto contra coluna numérica, como o PDO aceita
        assert conn.prepare("SELECT id FROM t WHERE id = :i").execute({"i": "2"}).fetch_column() == 2
        conn.exec("INSERT INTO t VALUES (3, '7')")
        assert conn.prepare("SELECT id FROM t WHERE nome = :n").execute({"n": 7}).fetch_column() == 3
        assert [r["id"] for r in conn.query("SELECT id FROM t ORDER BY id")] == [1, 2, 3]


def test_erro_do_driver_vira_banco_error(t: Any) -> None:
    with pytest.raises(BancoError):
        with TTransaction.open("teste") as conn:
            conn.exec("INSERT INTO t VALUES (1, 'a')")
            conn.exec("INSERT INTO t VALUES (1, 'a')")


def test_commit_de_transacao_quebrada_nao_passa_em_silencio(t: dict[str, Any]) -> None:
    if t["type"] == "sqlite":
        pytest.skip("só o PostgreSQL invalida a transação inteira")
    with pytest.raises(BancoError):
        with TTransaction.open("teste") as conn:
            conn.exec("INSERT INTO t VALUES (1, 'a')")
            with pytest.raises(BancoError):
                conn.exec("SELECT * FROM nada")
    assert TTransaction.get() is None


def test_config_em_toml(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "loja.toml").write_text('type = "sqlite"\nname = "${ARQ_TESTE}"\nflow = "1"\n', "utf-8")
    monkeypatch.setenv("ARQ_TESTE", str(tmp_path / "loja.db"))
    TConnection.set_config_path(tmp_path)
    try:
        info = TConnection.get_database_info("loja")
        assert info is not None
        assert info["file"] == "loja"
        info["type"] = "estragado"
        with TTransaction.open("loja") as conn:
            assert conn.query("SELECT 1 AS Um").fetch() == {"um": 1}
        assert TConnection.get_database_info("outra") is None
        with pytest.raises(NucleoError):
            TConnection.get_database_info("../loja")
    finally:
        TConnection.set_config_path(None)


def test_driver_desconhecido() -> None:
    with pytest.raises(NucleoError, match="oracle"):
        TTransaction.open("x", {"type": "oracle"})


def test_chave_estrangeira_ligada_no_sqlite(tmp_path: Path) -> None:
    with TTransaction.open("x", {"type": "sqlite", "name": str(tmp_path / "x.db")}) as conn:
        assert conn.query("PRAGMA foreign_keys").fetch_column() == 1


def test_quem_leu_antes_de_gravar_espera_a_outra(t: Any) -> None:
    """As duas leem, e só depois gravam. No SQLite a segunda era recusada na hora, sem esperar."""
    with TTransaction.open("teste") as conn:
        conn.exec("INSERT INTO t VALUES (1, 'a'), (2, 'b')")
    leram = threading.Barrier(2, timeout=10)
    falhas: list[Exception] = []

    def mudar(id: int) -> None:
        try:
            with escopo_requisicao(), TTransaction.open("teste") as conn:
                conn.query("SELECT * FROM t").fetch()  # para no meio da leitura, de propósito
                leram.wait()
                conn.prepare("UPDATE t SET nome = ? WHERE id = ?").execute(["novo", id])
        except Exception as erro:
            falhas.append(erro)

    linhas = [threading.Thread(target=mudar, args=(id,)) for id in (1, 2)]
    for linha in linhas:
        linha.start()
    for linha in linhas:
        linha.join()
    assert falhas == []
    with TTransaction.open("teste") as conn:
        assert conn.query("SELECT count(*) FROM t WHERE nome = 'novo'").fetch_column() == 2


@pytest.mark.parametrize(
    "comando",
    [
        "-- nota\nINSERT INTO t VALUES (9, 'x')",
        "WITH n AS (SELECT 9 AS id) INSERT INTO t SELECT id, 'x' FROM n",
        "INSERT INTO t VALUES (9, 'x') RETURNING id",
    ],
    ids=["comentario", "with", "returning"],
)
def test_todo_comando_que_grava_e_desfeito(t: Any, comando: str) -> None:
    with TTransaction.open("teste") as conn:
        conn.query("SELECT 1").fetch()
        conn.query(comando).fetch_all()
        TTransaction.rollback()
    assert contar() == 0


def test_sqlite_com_wal_e_cinco_segundos_de_espera(tmp_path: Path) -> None:
    with TTransaction.open("w", {"type": "sqlite", "name": str(tmp_path / "w.db")}) as conn:
        assert conn.query("PRAGMA journal_mode").fetch_column() == "wal"
        assert conn.query("PRAGMA busy_timeout").fetch_column() == 5000
