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
from app.model.admin.SystemGroup import SystemGroup
from app.model.admin.SystemProgram import SystemProgram
from app.model.admin.SystemRole import SystemRole
from app.model.admin.SystemUnit import SystemUnit
from app.model.admin.SystemUser import SystemUser
from app.service.auth.SystemPasswordService import SystemPasswordService
from nucleo.core import AdiantiApplicationLoader, BancoError, NucleoError
from nucleo.database import TConnection, TRecord, TTransaction
from tests.apoio_app import APP, bancos, bancos_vazios

MODELOS = sorted((APP / "model").rglob("System*.py"))
SEM_TABELA = {"SystemPermission", "SystemChangeLogTrait"}


def test_os_41_modelos_da_origem_existem_e_sete_sao_novos() -> None:
    por_pasta = {
        p: len(list((APP / "model" / p).rglob("System*.py"))) for p in ("admin", "communication", "log")
    }
    assert por_pasta == {"admin": 18, "communication": 22, "log": 8}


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


def test_primeira_execucao_cria_admin_e_user_como_na_origem(
    bancos_vazios: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    assert comando.main([]) == 0
    assert "Entre com admin / admin ou user / user." in capsys.readouterr().out
    with TTransaction.open("permission") as conn:
        admin, user = (SystemUser.authenticate(login, login) for login in ("admin", "user"))
        guardadas = [c["password"] for c in conn.query("SELECT password FROM system_users").fetch_all()]
        assert len(guardadas) == 2 and all(g.startswith("$scrypt$") for g in guardadas)
        assert admin.get_system_user_group_ids() == [1, 2, 3] and user.get_system_user_group_ids() == [2]
        assert admin.get_system_user_unit_ids() == user.get_system_user_unit_ids() == [1, 2]
        assert admin.frontpage.controller == user.frontpage.controller == "WelcomeView"
        SystemPasswordService.set_password(admin, "Outra#2233")

    assert comando.main([]) == 0  # a segunda vez não mostra nem volta a senha
    assert "admin" not in capsys.readouterr().out
    with TTransaction.open("permission"):
        SystemUser.authenticate("admin", "Outra#2233")


def test_senha_muda_de_uma_instalacao_para_outra(bancos: Any) -> None:
    from app.lib.util.senha import senha_aleatoria

    assert len({senha_aleatoria() for _ in range(50)}) == 50


def test_programas_dos_dados_iniciais(bancos: Any) -> None:
    comando.preparar()
    with TTransaction.open("permission"):
        assert SystemProgram.count() == len(PROGRAMAS) - len(DESATIVADOS) == 61
        de_admin, de_usuario, livre = (SystemGroup(id).get_system_programs() for id in (1, 2, 3))
        assert (len(de_admin), len(de_usuario), len(livre)) == (32, 27, 0)
        # default_screen = 30 no application.toml
        assert SystemProgram(30).controller == "WelcomeView"


def test_preparo_com_o_log_de_sql_ja_ligado(bancos_vazios: Any) -> None:
    info = TConnection.get_database_info("permission") or {}
    TConnection.set_database_info("permission", {**info, "slog": "SystemSqlLogService"})
    assert comando.preparar()


def test_trocar_a_senha_pelo_comando(bancos: Any, capsys: pytest.CaptureFixture[str]) -> None:
    assert comando.preparar()
    capsys.readouterr()
    assert comando.main(["nova-senha", "admin"]) == 0
    achada = re.search(r"Senha: (\S+)", capsys.readouterr().out)
    assert achada is not None
    with TTransaction.open("permission"):
        SystemUser.authenticate("admin", achada[1])
        with pytest.raises(NucleoError):
            SystemUser.authenticate("admin", "admin")
    with pytest.raises(NucleoError, match="Usuário não encontrado"):
        comando.main(["nova-senha", "ninguem"])
    assert comando.main(["outra"]) == 2


def test_comando_de_verdade_em_outro_processo(tmp_path: Path) -> None:
    """Com os TOML do repositório, a partir de uma pasta com a mesma forma da raiz do projeto."""
    (tmp_path / "app/config").mkdir(parents=True)
    (tmp_path / "app/database").mkdir()
    for nome in BANCOS:
        texto = (APP / f"config/{nome}.toml").read_text("utf-8")
        (tmp_path / f"app/config/{nome}.toml").write_text(texto, "utf-8")
    codigo = "import runpy, sys; sys.argv = ['x']; runpy.run_module('app.database', run_name='__main__')"
    # -c põe a pasta atual no caminho: o projeto vem antes, para o `app` certo ser importado
    codigo = f"import sys; sys.path.insert(0, {str(APP.parent)!r}); {codigo}"
    feito = subprocess.run(
        [sys.executable, "-X", "utf8", "-c", codigo],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert feito.returncode == 0, feito.stderr
    assert "admin / admin" in feito.stdout
    assert sorted(a.name for a in (tmp_path / "app/database").iterdir()) == [
        "communication.db",
        "log.db",
        "permission.db",
    ]


# --- código que não se repete ----------------------------------------------------------------------------


def _ate(tmp_path: Path, ultima: int) -> Path:
    """As migrações de permissão até este número."""
    for arquivo in (PASTA / "permission").glob("*.sql"):
        if int(arquivo.name[:4]) <= ultima:
            (tmp_path / "permission").mkdir(exist_ok=True)
            (tmp_path / "permission" / arquivo.name).write_bytes(arquivo.read_bytes())
    return tmp_path


def test_a_numeracao_continua_acima_de_todo_codigo_ja_usado(bancos_vazios: Any, tmp_path: Path) -> None:
    """Um sistema que já rodava com o maior mais 1: a tabela fica igual e a numeração não volta."""
    for banco in ("communication", "log"):
        with TTransaction.open(banco):
            migrar(banco)
    with TTransaction.open("permission") as conn:
        migrar("permission", _ate(tmp_path, 4))
        conn.query("INSERT INTO system_unit (id, name) VALUES (1, 'A')")
        conn.query("INSERT INTO system_group (id, name) VALUES (4, 'G')")
        for id, login in ((1, "ana"), (5, "bia")):
            conn.query(
                "INSERT INTO system_users (id, name, login, system_unit_id, otp_last_step) "
                f"VALUES ({id}, '{login}', '{login}', 1, 7)"
            )
        conn.query("INSERT INTO system_user_unit VALUES (1, 1, 1, 'Y')")
        antes = conn.query("SELECT * FROM system_users ORDER BY id").fetch_all()
    with TTransaction.open("communication") as conn:
        conn.query("INSERT INTO system_message (system_user_id, system_user_to_id) VALUES (1, 8)")
        conn.query("INSERT INTO system_folder_group (system_group_id) VALUES (6)")
    with TTransaction.open("log") as conn:
        conn.query("INSERT INTO system_change_log (tablename, pkvalue) VALUES ('system_users', '12')")
        conn.query("INSERT INTO system_change_log (tablename, pkvalue) VALUES ('system_unit', '3')")
    for _ in range(2):  # repetir não anda
        comando.preparar()
    with TTransaction.open("permission") as conn:
        assert conn.query("SELECT * FROM system_users ORDER BY id").fetch_all()[:2] == antes
        assert conn.query("SELECT manager FROM system_user_unit WHERE id = 1").fetch_all() == [
            {"manager": "Y"}
        ]
        assert SystemUser.create({"name": "C", "login": "c", "active": "Y"}).id == 13
        assert SystemGroup.create({"name": "H"}).id == 7
        assert SystemUnit.create({"name": "B"}).id == 4
        assert SystemRole.create({"name": "P"}).id == 1
        if conn.driver == "sqlite":
            assert conn.query("PRAGMA foreign_key_check").fetch_all() == []
            nomes = conn.query("SELECT name FROM sqlite_master WHERE tbl_name = 'system_users'").fetch_all()
            assert {"sys_users_login_idx", "sys_users_name_idx", "sys_user_program_idx"} <= {
                linha["name"] for linha in nomes
            }
    with pytest.raises(BancoError), TTransaction.open("permission") as conn:
        conn.query("INSERT INTO system_user_unit (id, system_user_id) VALUES (99, 99)")


def test_o_codigo_do_ultimo_excluido_nao_volta(bancos: Any) -> None:
    comando.preparar()
    with TTransaction.open("permission"):
        for modelo in (SystemUser, SystemGroup, SystemUnit, SystemRole):
            ultimo = modelo.create({"name": "Um", "login": "um"} if modelo is SystemUser else {"name": "Um"})
            codigo = ultimo.id
            ultimo.delete()
            novo = modelo.create(
                {"name": "Dois", "login": "dois"} if modelo is SystemUser else {"name": "Dois"}
            )
            assert novo.id > codigo


# --- e-mail de uma pessoa só -----------------------------------------------------------------------------


def test_email_repetido_fica_com_o_mais_antigo_ativo(
    bancos_vazios: Any, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with TTransaction.open("permission") as conn:
        migrar("permission", _ate(tmp_path, 5))
        for id, login, email, ativo in (
            (1, "saiu", "Ana@exemplo.com.br", "N"),
            (2, "ana", "ana@exemplo.com.br", "Y"),
            (3, "ana2", " ANA@exemplo.com.br ", "Y"),
            (4, "bia", "bia@exemplo.com.br", "N"),
            (5, "caio", "", "Y"),
            (6, "davi", "  ", "Y"),
            (7, "elisa", None, "Y"),
        ):
            conn.prepare(
                "INSERT INTO system_users (id, name, login, email, active) VALUES (?, ?, ?, ?, ?)"
            ).execute([id, login, login, email, ativo])
    comando.preparar()
    saida = capsys.readouterr().out
    with TTransaction.open("permission"):
        emails = {pessoa.login: pessoa.email for pessoa in SystemUser.order_by("id").load()}
    assert emails == {
        "saiu": None,
        "ana": "ana@exemplo.com.br",
        "ana2": None,
        "bia": "bia@exemplo.com.br",
        "caio": None,
        "davi": None,
        "elisa": None,
    }
    # quem ficou sem é avisado na tela do comando, com o dono: nada some calado
    avisos = [linha for linha in saida.splitlines() if "sem e-mail" in linha]
    assert len(avisos) == 2 and "saiu" in avisos[0] and "ana2" in avisos[1]
    assert all("já é de ana" in aviso for aviso in avisos)
    comando.preparar()
    assert "sem e-mail" not in capsys.readouterr().out


def test_suporte_volta_em_banco_antigo_para_quem_tem_perfil(bancos_vazios: Any, tmp_path: Path) -> None:
    with TTransaction.open("permission") as conn:
        migrar("permission", _ate(tmp_path, 6))
        for id, tela in ((5, "SystemUserList"), (32, "SystemProfileView")):
            conn.prepare("INSERT INTO system_program (id, name, controller) VALUES (?, ?, ?)").execute(
                [id, tela, tela]
            )
        for id, (grupo, programa) in enumerate(((1, 5), (2, 32), (3, 32)), start=1):
            conn.prepare("INSERT INTO system_group (id, name) VALUES (?, ?)").execute([grupo, "Grupo"])
            conn.prepare(
                "INSERT INTO system_group_program (id, system_group_id, system_program_id) VALUES (?, ?, ?)"
            ).execute([id, grupo, programa])
    comando.preparar()
    comando.preparar()
    with TTransaction.open("permission"):
        tela = SystemProgram.find_by_controller("SystemSupportForm")
        assert tela is not None and (tela.id, tela.name) == (33, "Suporte")
        com = [
            grupo.id
            for grupo in SystemGroup.order_by("id").load()
            if tela.id in [programa.id for programa in grupo.get_system_programs()]
        ]
        assert com == [2, 3]


def test_o_banco_recusa_email_repetido(bancos: Any) -> None:
    """Dois cadastros ao mesmo tempo passam os dois pela conferência da tela: quem segura é o índice."""
    with TTransaction.open("permission"):
        SystemUser.create({"name": "Ana", "login": "ana", "email": "ana@exemplo.com.br"})
        for login in ("sem1", "sem2"):  # sem e-mail pode repetir
            SystemUser.create({"name": login, "login": login})
    with pytest.raises(BancoError), TTransaction.open("permission"):
        SystemUser.create({"name": "Outra", "login": "outra", "email": "ANA@exemplo.com.br"})
