"""A demonstração do template: preparo e servidor em processos de verdade, sempre em uma pasta à parte."""

from __future__ import annotations

import os
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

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


def _rodar(*argumentos: str, pasta: Path) -> str:
    ambiente = {**os.environ, "DIACERTO_DEMO_PASTA": str(pasta)}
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


def test_demonstracao_abre_com_dados_e_a_segunda_vez_so_troca_a_senha(tmp_path: Path) -> None:
    pasta = tmp_path / "demo"
    primeira = _rodar("-m", "demonstracao", str(pasta), pasta=pasta)
    assert "Dados fictícios criados" in primeira
    _rodar("-c", _NAVEGAR, _senha(primeira), pasta=pasta)
    _rodar("-c", _ENTRAR_JUNTOS, _senha(primeira), pasta=pasta)
    segunda = _rodar("-m", "demonstracao", str(pasta), pasta=pasta)
    assert "Dados fictícios criados" not in segunda and _senha(segunda) != _senha(primeira)
    _rodar("-c", _NAVEGAR, _senha(segunda), pasta=pasta)
    _rodar("-c", _CONVERSAR, _senha(segunda), pasta=pasta)
    with sqlite3.connect(pasta / "permission.db") as conn:
        assert conn.execute("SELECT count(*) FROM system_users").fetchone() == (7,)
    with sqlite3.connect(pasta / "communication.db") as conn:  # as notícias não saem todas do mesmo dia
        for tabela, quantos in (("system_post", 3), ("system_post_comment", 3)):
            [(dias,)] = conn.execute(f"SELECT count(DISTINCT substr(created_at, 1, 10)) FROM {tabela}")
            assert dias == quantos, tabela
    # os anexos ficam na pasta da demonstração, e não na do projeto
    assert len(list((pasta / "files" / "system").rglob("*.*"))) == 4
    # a senha não fica em nenhum arquivo da pasta
    for arquivo in pasta.rglob("*"):
        assert not arquivo.is_file() or _senha(segunda).encode() not in arquivo.read_bytes(), arquivo.name
