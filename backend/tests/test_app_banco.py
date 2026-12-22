"""Migrações, dados iniciais e o comando `python -m app.database`."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from app.database import __main__ as comando
from app.database.dados_iniciais import DESATIVADOS, PROGRAMAS
from app.database.migracoes import BANCOS, PASTA, migrar
from app.lib.validator.TStrongPasswordValidator import TStrongPasswordValidator
from app.model.admin.SystemGroup import SystemGroup
from app.model.admin.SystemProgram import SystemProgram
from app.model.admin.SystemUser import SystemUser
from nucleo.core import AdiantiApplicationLoader, BancoError, NucleoError
from nucleo.database import TConnection, TRecord, TTransaction
from tests.apoio_app import APP, bancos, bancos_vazios

MODELOS = sorted((APP / "model").rglob("System*.py"))
SEM_TABELA = {"SystemPermission", "SystemChangeLogTrait"}


def test_os_41_modelos_da_origem_existem_e_quatro_sao_novos() -> None:
    por_pasta = {
        p: len(list((APP / "model" / p).rglob("System*.py"))) for p in ("admin", "communication", "log")
    }
    assert por_pasta == {"admin": 16, "communication": 21, "log": 8}


def test_cada_modelo_bate_com_a_sua_tabela(bancos: Any) -> None:
    """Todas as colunas declaradas existem na tabela, e nenhuma coluna da tabela ficou de fora."""
    vistas = set()
    for arquivo in MODELOS:
        classe = AdiantiApplicationLoader.autoload(arquivo.stem)
        assert classe is not None, arquivo.stem
        if arquivo.stem in SEM_TABELA:
            continue
        assert issubclass(classe, TRecord)
        nome = arquivo.relative_to(APP / "model").parts[0]
        banco = {"admin": "permission"}.get(nome, nome)
        with TTransaction.open(banco) as conn:
            colunas = conn.query(f"SELECT * FROM {classe.TABLENAME}").columns
        assert {"id", *classe().get_attributes()} == set(colunas), arquivo.stem
        vistas.add(classe.TABLENAME)
    sql = "".join(a.read_text("utf-8") for a in PASTA.rglob("*.sql"))
    assert vistas == set(re.findall(r"CREATE TABLE (\w+)", sql))


def test_migrar_de_novo_nao_faz_nada(bancos: Any) -> None:
    for nome in BANCOS:
        with TTransaction.open(nome):
            assert migrar(nome) == []


def _pasta(tmp_path: Path, **arquivos: str) -> Path:
    pasta = tmp_path / "migracoes"
    (pasta / "log").mkdir(parents=True, exist_ok=True)
    for nome, sql in arquivos.items():
        (pasta / "log" / f"{nome}.sql").write_text(sql, "utf-8")
    return pasta


def test_migracao_nova_entra_e_a_que_falha_nao_deixa_nada(bancos_vazios: Any, tmp_path: Path) -> None:
    um = "-- a; b\nCREATE TABLE a (x varchar(9) DEFAULT ';');\nINSERT INTO a VALUES ('1; 2');\n"
    pasta = _pasta(tmp_path, **{"_x": um})
    (pasta / "log/_x.sql").rename(pasta / "log/0001_um.sql")
    with TTransaction.open("log"):
        assert migrar("log", pasta) == ["0001_um.sql"]
    (pasta / "log/0002_dois.sql").write_text(
        "CREATE TABLE b (x integer);\nCREATE TABLE a (x integer);", "utf-8"
    )
    with pytest.raises(BancoError), TTransaction.open("log"):
        migrar("log", pasta)
    (pasta / "log/0002_dois.sql").write_text("CREATE TABLE b (x integer);", "utf-8")
    with TTransaction.open("log") as conn:
        assert migrar("log", pasta) == ["0002_dois.sql"]
        assert conn.query("SELECT x FROM a").fetch_all() == [{"x": "1; 2"}]


def test_migracao_aplicada_nao_pode_mudar_mas_a_quebra_de_linha_pode(
    bancos_vazios: Any, tmp_path: Path
) -> None:
    pasta = _pasta(tmp_path)
    arquivo = pasta / "log/0002_dois.sql"
    arquivo.write_bytes(b"CREATE TABLE a (\n x integer);\n")
    with TTransaction.open("log"):
        migrar("log", pasta)
    arquivo.write_bytes(b"CREATE TABLE a (\r\n x integer);\r\n")
    with TTransaction.open("log"):
        assert migrar("log", pasta) == []
    (pasta / "log/0001_atrasada.sql").write_text("CREATE TABLE c (x integer);", "utf-8")
    with pytest.raises(NucleoError, match="número antigo"), TTransaction.open("log"):
        migrar("log", pasta)
    (pasta / "log/0001_atrasada.sql").unlink()
    arquivo.write_text("CREATE TABLE a (y integer);", "utf-8")
    with pytest.raises(NucleoError, match="alterada"), TTransaction.open("log"):
        migrar("log", pasta)


@pytest.mark.parametrize("nome", ["um.sql", "1_um.sql"])
def test_nome_de_migracao_invalido_e_recusado(bancos_vazios: Any, tmp_path: Path, nome: str) -> None:
    pasta = _pasta(tmp_path)
    (pasta / "log" / nome).write_text("SELECT 1;", "utf-8")
    with pytest.raises(NucleoError, match="nome inválido"), TTransaction.open("log"):
        migrar("log", pasta)


def test_os_tres_bancos_podem_ser_um_so(bancos_vazios: Any) -> None:
    info = TConnection.get_database_info("log")
    assert info is not None
    for nome in BANCOS:
        TConnection.set_database_info(nome, info)
        with TTransaction.open(nome):
            assert migrar(nome)[0] == "0001_inicial.sql"


# --- dados iniciais ------------------------------------------------------------------------------------


def test_primeira_execucao_cria_o_admin_com_senha_unica(
    bancos_vazios: Any,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert comando.main([]) == 0
    saida = capsys.readouterr().out
    senha = re.search(r"Senha: (\S+)", saida)
    assert senha is not None and saida.count(senha[1]) == 1
    TStrongPasswordValidator().validate("Senha", senha[1])
    with TTransaction.open("permission") as conn:
        admin = SystemUser.authenticate("admin", senha[1])
        assert senha[1] not in str(conn.query("SELECT * FROM system_users").fetch_all())
        assert admin.get_system_user_group_ids() == [1, 2, 3]
        assert admin.frontpage.controller == "WelcomeView"
        assert SystemUser.count() == 1

    assert comando.main([]) == 0  # a segunda vez não mostra nem troca a senha
    assert "Senha" not in capsys.readouterr().out
    with TTransaction.open("permission"):
        SystemUser.authenticate("admin", senha[1])


def test_senha_muda_de_uma_instalacao_para_outra(bancos: Any) -> None:
    from app.lib.util.senha import senha_aleatoria

    assert len({senha_aleatoria() for _ in range(50)}) == 50


def test_programas_dos_dados_iniciais(bancos: Any) -> None:
    comando.preparar()
    with TTransaction.open("permission"):
        assert SystemProgram.count() == len(PROGRAMAS) - len(DESATIVADOS) == 60
        de_admin, de_usuario, livre = (SystemGroup(id).get_system_programs() for id in (1, 2, 3))
        assert (len(de_admin), len(de_usuario), len(livre)) == (32, 26, 0)
        # default_screen = 30 no application.toml
        assert SystemProgram(30).controller == "WelcomeView"


def test_preparo_com_o_log_de_sql_ja_ligado(bancos_vazios: Any) -> None:
    info = TConnection.get_database_info("permission") or {}
    TConnection.set_database_info("permission", {**info, "slog": "SystemSqlLogService"})
    assert comando.preparar() is not None


def test_trocar_a_senha_pelo_comando(bancos: Any, capsys: pytest.CaptureFixture[str]) -> None:
    antiga = comando.preparar()
    assert antiga is not None
    capsys.readouterr()
    assert comando.main(["nova-senha", "admin"]) == 0
    achada = re.search(r"Senha: (\S+)", capsys.readouterr().out)
    assert achada is not None
    with TTransaction.open("permission"):
        SystemUser.authenticate("admin", achada[1])
        with pytest.raises(NucleoError):
            SystemUser.authenticate("admin", antiga)
    with pytest.raises(NucleoError, match="Usuário não encontrado"):
        comando.main(["nova-senha", "ninguem"])
    assert comando.main(["outra"]) == 2


def test_comando_de_verdade_em_outro_processo(tmp_path: Path) -> None:
    """Com os TOML do repositório, a partir de uma pasta com a mesma forma de backend/."""
    (tmp_path / "app/config").mkdir(parents=True)
    (tmp_path / "app/database").mkdir()
    for nome in BANCOS:
        texto = (APP / f"config/{nome}.toml").read_text("utf-8")
        (tmp_path / f"app/config/{nome}.toml").write_text(texto, "utf-8")
    codigo = "import runpy, sys; sys.argv = ['x']; runpy.run_module('app.database', run_name='__main__')"
    # -c põe a pasta atual no caminho: o backend vem antes, para o `app` certo ser importado
    codigo = f"import sys; sys.path.insert(0, {str(APP.parent)!r}); {codigo}"
    feito = subprocess.run(
        [sys.executable, "-X", "utf8", "-c", codigo],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert feito.returncode == 0, feito.stderr
    assert "Senha: " in feito.stdout
    assert sorted(a.name for a in (tmp_path / "app/database").iterdir()) == [
        "communication.db",
        "log.db",
        "permission.db",
    ]
