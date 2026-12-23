"""A demonstração do template: preparo e servidor em processos de verdade, sempre em uma pasta à parte."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
_NAVEGAR = """
import sys
from fastapi.testclient import TestClient
from demonstracao.servidor import app
from tests.apoio_telas import Navegador, erros
tela = Navegador(TestClient(app, base_url="https://localhost"), sys.argv[1])
def entrar(login):
    tela("LoginForm", "on_logout", static="1")
    assert not erros(tela.entrar(login)), login
    return tela.casca()
casca = entrar("admin")
assert casca["company"]["name"] == "Papelaria Centro" and casca["messages"]["count"] == 2, casca["messages"]
for classe, metodo, esperado in (
    ("SystemUserList", "", "Elisa Moura"),
    ("SystemUnitList", "", "Papelaria Praia"),
    ("SystemMessageList", "filter_inbox", "Pedido de cadernos"),
    ("SystemNotificationList", "", "Contrato para assinar"),
    ("SystemDriveList", "", "Lista de compras"),
    ("SystemWikiSearchList", "on_reload", "Como pedir férias"),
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
"""

# abre mensagens, e por isso roda uma vez só, no fim: as não lidas mudam
_CONVERSAR = """
import re
import sys
from fastapi.testclient import TestClient
from demonstracao.servidor import app
from tests.apoio_telas import Navegador, erros
tela = Navegador(TestClient(app, base_url="https://localhost"), sys.argv[1])
assert not erros(tela.entrar("admin"))
casca = tela.casca()
assert "aluguel-loja-centro" not in str(tela("SystemDriveList"))  # está dentro de Contratos
mensagem = casca["messages"]["items"][1]["action"]["params"]["id"]
aberta = str(tela("SystemMessageFormView", "on_view", id=mensagem))
[anexo] = set(re.findall(r"/engine/download[?]signed=[^'&]+", aberta))
baixado = tela.cliente.get(anexo)
assert baixado.status_code == 200 and "Fornecedor B" in baixado.text, baixado.status_code
for pasta, esperado in (("archived", "Entrega de novembro"), ("trash", "Teste"), ("sent", "Inventário")):
    assert esperado in str(tela("SystemMessageList", f"filter_{pasta}")), pasta
tela("LoginForm", "on_logout", static="1")
assert not erros(tela.entrar("ana"))
[aviso] = [m for m in tela.casca()["messages"]["items"] if "Davi" in m["label"]]
todos = tela("SystemMessageForm", "on_reply_all", id=aviso["action"]["params"]["id"])
assert not erros(todos) and "Davi Lopes" in str(todos)  # é da outra loja: só por estar na conversa
"""

# todos os logins da demonstração entram ao mesmo tempo, várias vezes: o SQLite só deixa um gravar por vez
_ENTRAR_JUNTOS = """
import sys
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from demonstracao.servidor import app
from tests.apoio_telas import Navegador
def entrar(login):
    tela = Navegador(TestClient(app, base_url="https://localhost"), sys.argv[1])
    for _ in range(4):
        tela.entrar(login)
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
from demonstracao.servidor import app
from tests.apoio_telas import Navegador, erros
telas = [Navegador(TestClient(app, base_url="https://localhost"), sys.argv[1]) for _ in range(6)]
for tela in telas:  # uma por vez: seis entradas juntas no mesmo login são barradas
    assert not erros(tela.entrar("admin"))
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
from demonstracao.ambiente import ligar
from nucleo.database import TTransaction
ligar(Path(os.environ["DIACERTO_DEMO_PASTA"]))
for banco, coluna, tabela in (
    ("permission", "id", "system_users"),
    ("communication", "substr(created_at, 1, 10)", "system_post"),
    ("communication", "substr(created_at, 1, 10)", "system_post_comment"),
):
    with TTransaction.open(banco) as conn:
        print(conn.query(f"SELECT count(DISTINCT {coluna}) FROM {tabela}").fetch_column())
"""


def _rodar(*argumentos: str, pasta: Path, banco: str) -> str:
    ambiente = {**os.environ, "DIACERTO_DEMO_PASTA": str(pasta), "DIACERTO_DEMO_BANCO": banco}
    ambiente.pop("DIACERTO_SEED", None)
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


def _senha(saida: str) -> str:
    achada = re.search(r"Senha: (\S+)", saida)
    assert achada is not None, saida
    return achada[1]


@pytest.mark.parametrize("banco", ["sqlite", "postgres"], ids=["sqlite", "pgsql"])
def test_demonstracao_abre_com_dados_e_a_segunda_vez_so_troca_a_senha(tmp_path: Path, banco: str) -> None:
    if banco == "postgres":
        pytest.importorskip("pgserver")
    pasta = tmp_path / "demo"

    def rodar(*argumentos: str) -> str:
        return _rodar(*argumentos, pasta=pasta, banco=banco)

    try:
        primeira = rodar("-m", "demonstracao", str(pasta))
        assert "Dados fictícios criados" in primeira
        rodar("-c", _NAVEGAR, _senha(primeira))
        rodar("-c", _ENTRAR_JUNTOS, _senha(primeira))
        rodar("-m", "demonstracao", "--parar", str(pasta))  # como o Ctrl+C: os dados continuam lá
        segunda = rodar("-m", "demonstracao", str(pasta))
        assert "Dados fictícios criados" not in segunda and _senha(segunda) != _senha(primeira)
        rodar("-c", _NAVEGAR, _senha(segunda))
        rodar("-c", _CONVERSAR, _senha(segunda))
        # as notícias e os comentários não saem todos do mesmo dia
        assert rodar("-c", _CONTAR).split() == ["7", "3", "3"]
        if banco == "postgres":
            rodar("-c", _GRAVAR_JUNTOS, _senha(segunda))
            assert rodar("-c", _CONTAR).split()[0] == "31"
    finally:
        rodar("-m", "demonstracao", "--parar", str(pasta))
    assert (pasta / "permission.db").exists() == (banco == "sqlite")
    assert not (pasta / "postgres" / "postmaster.pid").exists()
    # os anexos ficam na pasta da demonstração, e não na do projeto
    assert len(list((pasta / "files" / "system").rglob("*.*"))) == 4
    # a senha não fica em nenhum arquivo da pasta
    for arquivo in pasta.rglob("*"):
        assert not arquivo.is_file() or _senha(segunda).encode() not in arquivo.read_bytes(), arquivo.name
