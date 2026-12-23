"""A demonstração do template: preparo e servidor em processos de verdade, sempre em uma pasta à parte."""

from __future__ import annotations

import contextlib
import os
import subprocess
import sys
import time
from pathlib import Path

import psutil
import pytest

RAIZ = Path(__file__).resolve().parents[1]
_NAVEGAR = """
import sys
from fastapi.testclient import TestClient
from exemplos.demonstracao.servidor import app
from tests.apoio_telas import Navegador, erros
tela = Navegador(TestClient(app, base_url="https://localhost"), "")
def entrar(login):
    tela("LoginForm", "on_logout", static="1")
    assert not erros(tela.entrar(login, login)), login
    return tela.casca()
entrar("user")
casca = entrar("admin")
assert "senha padrão" in casca["notice"]["text"] and casca["notice"]["always"]
assert casca["company"]["name"] == "Unidade 1" and casca["messages"]["count"] == 2, casca["messages"]
# depois de todos entrarem juntos, as 10 entradas mais novas podem não ter a carla
tela("SystemAccessLogList", "on_change_limit", static="1", limit="100")
for classe, metodo, esperado in (
    ("SystemUserList", "", "Elisa Moura"),
    ("SystemUnitList", "", "Unidade 2"),
    ("SystemMessageList", "filter_inbox", "Planilha de exemplo"),
    ("SystemNotificationList", "", "Mensagem nova"),
    ("SystemDriveList", "", "Lista de tarefas"),
    ("SystemWikiSearchList", "on_reload", "Primeiros passos"),
    ("SystemPostFeedView", "", "Horário de fim de ano"),
    ("SystemScheduleList", "", "Avisar acessos"),
    ("SystemAccessLogList", "", "carla"),
    ("SystemLogDashboard", "", ""),
    ("SystemAdministrationDashboard", "", ""),
):
    envelope = tela(classe, metodo)
    assert tela.status == 200 and not erros(envelope) and esperado in str(envelope), classe
entrar("ana")
lista = str(tela("SystemUnitUsersList"))
assert "Bruno Reis" in lista and "Davi Lopes" not in lista
assert "notice" not in tela.casca()
"""

# abre mensagens, e por isso roda uma vez só, no fim: as não lidas mudam
_CONVERSAR = """
import re
import sys
from fastapi.testclient import TestClient
from exemplos.demonstracao.servidor import app
from tests.apoio_telas import Navegador, erros
tela = Navegador(TestClient(app, base_url="https://localhost"), "")
assert not erros(tela.entrar("admin", "admin"))
casca = tela.casca()
assert "documento-exemplo" not in str(tela("SystemDriveList"))  # está dentro de Geral
mensagem = casca["messages"]["items"][1]["action"]["params"]["id"]
aberta = str(tela("SystemMessageFormView", "on_view", id=mensagem))
[anexo] = set(re.findall(r"/engine/download[?]signed=[^'&]+", aberta))
baixado = tela.cliente.get(anexo)
assert baixado.status_code == 200 and "Item B" in baixado.text, baixado.status_code
pastas = {"archived": "Relatório de novembro", "trash": "Teste", "sent": "Reunião de janeiro"}
for pasta, esperado in pastas.items():
    assert esperado in str(tela("SystemMessageList", f"filter_{pasta}")), pasta
tela("LoginForm", "on_logout", static="1")
assert not erros(tela.entrar("ana", "ana"))
[aviso] = [m for m in tela.casca()["messages"]["items"] if "Davi" in m["label"]]
todos = tela("SystemMessageForm", "on_reply_all", id=aviso["action"]["params"]["id"])
assert not erros(todos) and "Davi Lopes" in str(todos)  # é da outra unidade: só por estar na conversa
"""

# todos os logins da demonstração entram ao mesmo tempo, várias vezes: o SQLite só deixa um gravar por vez
_ENTRAR_JUNTOS = """
import sys
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from exemplos.demonstracao.servidor import app
from tests.apoio_telas import Navegador
def entrar(login):
    tela = Navegador(TestClient(app, base_url="https://localhost"), "")
    for _ in range(4):
        tela.entrar(login, login)
        assert tela.status == 200, (login, tela.status)
        tela("SystemMessageList", "filter_inbox")
        assert tela.status == 200, (login, tela.status)
with ThreadPoolExecutor(6) as juntos:
    list(juntos.map(entrar, ["admin", "ana", "bruno", "carla", "davi", "elisa"]))
"""

# só no PostgreSQL: seis pessoas cadastrando e escrevendo no mesmo instante
_GRAVAR_JUNTOS = """
import sys
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from exemplos.demonstracao.servidor import app
from tests.apoio_telas import Navegador, erros
telas = [Navegador(TestClient(app, base_url="https://localhost"), "") for _ in range(6)]
for tela in telas:  # uma por vez: seis entradas juntas no mesmo login são barradas
    assert not erros(tela.entrar("admin", "admin"))
def gravar(quem):
    tela = telas[quem]
    for vez in range(4):
        login = f"nova{quem}x{vez}"
        pessoa = {"name": login, "login": login, "email": f"{login}@exemplo.com.br", "system_unit_id": "1"}
        senha = {"password": "Certa#12345", "repassword": "Certa#12345"}
        texto = {"subject": login, "message": "Oi"}
        listas = {"group_list": ["1", "2"], "unit_list": ["1", "2"]}
        for resposta in (
            tela("SystemUserForm", "on_save", **pessoa, **senha, **listas),
            tela("SystemMessageForm", "on_send", static="1", system_user_to_id=["2"], **texto),
        ):
            assert tela.status == 200 and not erros(resposta), (login, tela.status, resposta["commands"])
with ThreadPoolExecutor(6) as juntos:
    list(juntos.map(gravar, range(6)))
"""

# o que ficou no banco, qualquer que seja ele
_CONTAR = """
import os
from pathlib import Path
from exemplos.demonstracao.ambiente import ligar
from nucleo.database import TTransaction
ligar(Path(os.environ["PYLAR_DEMO_PASTA"]))
for banco, coluna, tabela in (
    ("permission", "id", "system_users"),
    ("communication", "substr(created_at, 1, 10)", "system_post"),
    ("communication", "substr(created_at, 1, 10)", "system_post_comment"),
):
    with TTransaction.open(banco) as conn:
        print(conn.query(f"SELECT count(DISTINCT {coluna}) FROM {tabela}").fetch_column())
"""


def _rodar(*argumentos: str, pasta: Path, banco: str) -> str:
    ambiente = {**os.environ, "PYLAR_DEMO_PASTA": str(pasta), "PYLAR_DEMO_BANCO": banco}
    ambiente.pop("PYLAR_SEED", None)
    feito = subprocess.run(
        [sys.executable, "-X", "utf8", *argumentos],
        cwd=RAIZ,
        env=ambiente,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert feito.returncode == 0, feito.stderr[-3000:]
    return feito.stdout


@pytest.mark.parametrize("banco", ["sqlite", "postgres"], ids=["sqlite", "pgsql"])
def test_demonstracao_abre_com_dados_e_a_segunda_vez_mantem_tudo(tmp_path: Path, banco: str) -> None:
    if banco == "postgres":
        pytest.importorskip("pgserver")
    pasta = tmp_path / "demo"

    def rodar(*argumentos: str) -> str:
        return _rodar(*argumentos, pasta=pasta, banco=banco)

    try:
        primeira = rodar("-m", "exemplos.demonstracao", str(pasta))
        assert "Dados fictícios criados" in primeira
        assert "  admin / admin\n  user / user\n  ana / ana (gestora da unidade)\n" in primeira
        rodar("-c", _NAVEGAR)
        rodar("-c", _ENTRAR_JUNTOS)
        rodar("-m", "exemplos.demonstracao", "--parar", str(pasta))  # como o Ctrl+C: os dados continuam lá
        segunda = rodar("-m", "exemplos.demonstracao", str(pasta))
        assert "Dados fictícios criados" not in segunda and "  admin / admin\n" in segunda
        rodar("-c", _NAVEGAR)
        rodar("-c", _CONVERSAR)
        # as notícias e os comentários não saem todos do mesmo dia
        assert rodar("-c", _CONTAR).split() == ["8", "3", "3"]
        if banco == "postgres":
            rodar("-c", _GRAVAR_JUNTOS)
            assert rodar("-c", _CONTAR).split()[0] == "32"
    finally:
        rodar("-m", "exemplos.demonstracao", "--parar", str(pasta))
    assert (pasta / "permission.db").exists() == (banco == "sqlite")
    assert not (pasta / "postgres" / "postmaster.pid").exists()
    # os anexos ficam na pasta da demonstração, e não na do projeto
    assert len(list((pasta / "files" / "system").rglob("*.*"))) == 4


def _derrubar(pasta: Path) -> None:
    """Como o computador desligando: todos os processos cortados no meio."""
    postmaster = psutil.Process(int((pasta / "postgres" / "postmaster.pid").read_bytes().split()[0]))
    processos = [*postmaster.children(recursive=True), postmaster]
    for processo in processos:
        with contextlib.suppress(psutil.NoSuchProcess):
            processo.kill()
    psutil.wait_procs(processos, timeout=20)


def test_banco_cortado_no_meio_reabre_de_primeira_com_os_dados(tmp_path: Path) -> None:
    pytest.importorskip("pgserver")
    pasta = tmp_path / "demo"

    def rodar(*argumentos: str) -> str:
        return _rodar(*argumentos, pasta=pasta, banco="postgres")

    try:
        rodar("-m", "exemplos.demonstracao", str(pasta))
        _derrubar(pasta)
        assert (pasta / "postgres" / "postmaster.pid").exists()  # ficou para trás
        # o rodar-template.ps1 começa desligando o que tiver sobrado
        rodar("-m", "exemplos.demonstracao", "--parar", str(pasta))
        assert "Dados fictícios criados" not in rodar("-m", "exemplos.demonstracao", str(pasta))
        assert rodar("-c", _CONTAR).split() == ["8", "3", "3"]
        _derrubar(pasta)
        rodar("-m", "exemplos.demonstracao", str(pasta))  # e também sem desligar antes
        # preso ao desligar: `parar` corta só o banco desta pasta
        rodar(
            "-c",
            "import sys; from exemplos.demonstracao.postgres import *;"
            "from exemplos.demonstracao.postgres import _cortar;"
            "_cortar(Path(sys.argv[1]).resolve() / 'postgres')",
            str(pasta),
        )
        rodar("-m", "exemplos.demonstracao", str(pasta))
    finally:
        rodar("-m", "exemplos.demonstracao", "--parar", str(pasta))
    assert not (pasta / "postgres" / "postmaster.pid").exists()


# prepara a demonstração em uma janela própria e fecha essa janela no X, que mata tudo que estiver preso a ela
_FECHAR_NO_X = """
import ctypes
import sys
import time
from exemplos.demonstracao.__main__ import main
main(sys.argv[1:])
janela = ctypes.windll.kernel32.GetConsoleWindow()
assert janela
ctypes.windll.user32.PostMessageW(janela, 0x0010, 0, 0)  # WM_CLOSE
time.sleep(60)
"""


@pytest.mark.skipif(sys.platform != "win32", reason="a janela de console é do Windows")
def test_janela_fechada_no_x_nao_derruba_o_banco_e_a_proxima_abre(tmp_path: Path) -> None:
    pytest.importorskip("pgserver")
    pasta = tmp_path / "demo"

    def rodar(*argumentos: str) -> str:
        return _rodar(*argumentos, pasta=pasta, banco="postgres")

    escondida = subprocess.STARTUPINFO(dwFlags=subprocess.STARTF_USESHOWWINDOW, wShowWindow=0)
    inicio = time.monotonic()
    try:
        fechada = subprocess.run(
            [sys.executable, "-X", "utf8", "-c", _FECHAR_NO_X, str(pasta)],
            cwd=RAIZ,
            env={**os.environ, "PYLAR_DEMO_PASTA": str(pasta), "PYLAR_DEMO_BANCO": "postgres"},
            creationflags=subprocess.CREATE_NEW_CONSOLE,
            startupinfo=escondida,
        )
        assert fechada.returncode != 0 and time.monotonic() - inicio < 60  # foi o X, e não o fim do sleep
        assert rodar("-c", _CONTAR).split() == ["8", "3", "3"]  # com o banco que continuou ligado
        rodar("-m", "exemplos.demonstracao", "--parar", str(pasta))
        assert "Dados fictícios criados" not in rodar("-m", "exemplos.demonstracao", str(pasta))
        registro = (pasta / "postgres.log").read_text("utf-8", errors="replace")
        assert "interrupted" not in registro and "not properly shut down" not in registro
    finally:
        rodar("-m", "exemplos.demonstracao", "--parar", str(pasta))


_LIGAR = """
import os
from pathlib import Path
from app.lib.util.senha import gerar_hash
from app.model.admin.SystemUser import SystemUser
from app.service.auth.SystemPasswordService import SystemPasswordService
from exemplos.demonstracao.ambiente import ligar
from nucleo.database import TTransaction
ligar(Path(os.environ["PYLAR_DEMO_PASTA"]))
"""
# demonstração de antes da conta `user`, com senha sorteada
_ENVELHECER = """
with TTransaction.open("permission") as conn:
    for tabela in ("system_user_group", "system_user_unit"):
        conn.query(f"DELETE FROM {tabela} WHERE system_user_id = 2")
    conn.query("DELETE FROM system_users WHERE id = 2")
    conn.prepare("UPDATE system_users SET password = ?").execute([gerar_hash("Sorteada#99")])
"""
_TROCAR = """
with TTransaction.open("permission"):
    SystemPasswordService.set_password(SystemUser.new_from_login("admin"), "Outra#2233")
"""


def test_demonstracao_antiga_ganha_as_contas_e_a_senha_trocada_fica(tmp_path: Path) -> None:
    pasta = tmp_path / "demo"

    def rodar(*argumentos: str) -> str:
        return _rodar(*argumentos, pasta=pasta, banco="sqlite")

    rodar("-m", "exemplos.demonstracao", str(pasta))
    rodar("-c", _LIGAR + _ENVELHECER)
    assert "  admin / admin\n  user / user\n  ana / ana" in rodar("-m", "exemplos.demonstracao", str(pasta))
    rodar("-c", _LIGAR + _TROCAR)
    saida = rodar("-m", "exemplos.demonstracao", str(pasta))
    assert "  admin / a que você escolheu\n  user / user\n" in saida and "Outra#2233" not in saida
