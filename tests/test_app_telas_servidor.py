"""Ferramentas do administrador, programas desativados e páginas de quem ainda não entrou."""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path
from typing import Any

import psutil
import pytest

from app.database.dados_iniciais import DESATIVADOS, PROGRAMAS
from app.model.admin.SystemPreference import SystemPreference
from app.model.admin.SystemProgram import SystemProgram
from app.model.admin.SystemUser import SystemUser
from app.service.system.AdiantiFileHashGeneratorService import AdiantiFileHashGeneratorService
from app.service.system.SystemServerInformationService import SystemServerInformationService
from arquivos import main as registrar_arquivos
from nucleo.core import AdiantiApplicationLoader
from nucleo.database import TTransaction
from tests.apoio_app import APP, bancos, bancos_vazios
from tests.apoio_telas import Navegador, config_do_app, destino, erros, navegador, nos
from tests.test_app_telas_admin import admin, criar, linhas

FERRAMENTAS = ("SystemInformationView", "SystemFilesDiff", "SystemDataBrowser")


def texto(envelope: dict[str, Any]) -> str:
    return json.dumps(envelope, ensure_ascii=False)


# --- programas -------------------------------------------------------------------------------------------


def test_programa_desativado_nao_existe_em_lugar_nenhum(admin: Navegador) -> None:
    with TTransaction.open("permission"):
        cadastrados = {str(p.controller) for p in SystemProgram.get()}
        assert SystemProgram(30).controller == "WelcomeView"  # os ids não andaram
    assert not cadastrados & DESATIVADOS
    assert cadastrados == {classe for _, _, classe in PROGRAMAS} - DESATIVADOS
    menus = "".join(arquivo.read_text("utf-8") for arquivo in APP.parent.glob("menu*.xml"))
    assert not [classe for classe in DESATIVADOS if classe in menus]
    assert not [classe for classe in DESATIVADOS if AdiantiApplicationLoader.autoload(classe)]


def test_abrir_nunca_da_erro(admin: Navegador) -> None:
    admin("SystemProgramList", "on_change_limit", limit="100", static="1")
    with TTransaction.open("permission"):
        programas = {str(p.id): str(p.controller) for p in SystemProgram.get()}
    com_abrir = [
        programas[str(linha["cells"]["id"])]
        for linha in linhas(admin("SystemProgramList"))
        if "on_open" in json.dumps(linha)
    ]
    so_do_gestor = {"SystemUnitUsersList", "SystemUnitUserForm"}  # o administrador da instalação não é
    assert set(com_abrir) == set(programas.values()) - so_do_gestor
    for classe in com_abrir:
        alvo = destino(admin("SystemProgramList", "on_open", controller=classe, static="1"))
        envelope = admin(alvo["class"], alvo.get("method") or "")
        assert admin.status == 200 and not erros(envelope), classe


def test_abrir_programa_sem_tela_avisa(admin: Navegador) -> None:
    envelope = admin("SystemProgramList", "on_open", controller="SystemSQLPanel", static="1")
    assert erros(envelope) and "load_page" not in texto(envelope)


# --- ferramentas -----------------------------------------------------------------------------------------


@pytest.mark.parametrize("classe", FERRAMENTAS)
def test_ferramenta_so_abre_para_administrador(admin: Navegador, classe: str) -> None:
    """Nem quem recebeu o programa por engano, em outro grupo."""
    bia = criar("bia")
    with TTransaction.open("permission"):
        programa = SystemProgram.find_by_controller(classe)
        assert programa is not None
        SystemUser(bia).add_system_user_program(programa)
    admin("LoginForm", "on_logout", static="1")
    admin.entrar("bia", "Certa#1234")
    for metodo, static in (("", ""), ("on_reload", "1"), ("on_search", "1")):
        envelope = admin(classe, metodo, static=static, table="permission.system_users")
        assert erros(envelope) or admin.status in (403, 404), metodo
        assert "Administrador" not in texto(envelope)


def test_informacoes_do_servidor_sem_segredo(admin: Navegador, config_do_app: dict[str, Any]) -> None:
    config_do_app["general"]["rest_key"] = "chave-rest-secreta"
    envelope = admin("SystemInformationView")
    pagina = texto(envelope["page"])
    assert not erros(envelope)
    assert "Python" in pagina and "fastapi" in pagina and "permission" in pagina
    for segredo in ("s" * 32, "chave-rest-secreta", str(APP.parent), str(Path.home())):
        assert json.dumps(segredo)[1:-1] not in pagina


def test_informacoes_medem_o_servidor(admin: Navegador, monkeypatch: pytest.MonkeyPatch) -> None:
    giga = 1024**3
    medidas: dict[str, Any] = {
        "get_memory": [{"name": "RAM", "used": 3 * giga, "total": 4 * giga, "free": giga, "percent": 75.2}],
        "get_processors": [
            {"vendor": "V", "model": "M", "frequency": 2500, "percent": 90.0},
            {"vendor": "V", "model": "M", "frequency": None, "percent": 10.0},
        ],
        "get_disks": [
            {
                "name": "/dev/sda1",
                "mount": "/dados",
                "filesystem": "ext4",
                "used": 512,
                "total": 2048 * giga,
                "free": 2048 * giga,
                "percent": 0,
            }
        ],
        "get_network": [
            {
                "name": "eth0",
                "type": "Ethernet",
                "speed": 1000,
                "sent": 1536,
                "received": None,
                "status": "up",
            },
            {"name": "wlan0", "type": "Wi-Fi", "speed": None, "sent": 0, "received": 0, "status": "down"},
        ],
        "get_temperatures": [{"name": "Núcleo 0", "value": 51.4}],
        "get_uptime": timedelta(days=5, hours=2, minutes=35),
        "get_process_count": 260,
    }
    for nome, valor in medidas.items():
        monkeypatch.setattr(SystemServerInformationService, nome, lambda v=valor: v)
    pagina = admin("SystemInformationView")["page"]
    barras = [(b["props"]["value"], b["props"]["class"]) for b in nos(pagina, "TProgressBar")]
    assert barras == [(75, "warning"), (90, "danger"), (10, "success"), (0, "success")]
    [circulo] = nos(pagina, "TPieChart")
    assert circulo["props"]["center"]["value"] == "50%"
    tudo = texto(pagina)
    for parte in (
        "3,0 GB / 4,0 GB",
        "2,50 GHz",
        "512 B / 2,0 TB",
        "/dados",
        "ext4",
        "1000 Mb/s",
        "1,5 KB",
        "Desconectada",
        "51 °C",
        "5 dia(s), 2 h 35 min",
        "260",
    ):
        assert parte in tudo, parte
    medidas["get_temperatures"].clear()  # o Windows não informa: o quadro some
    assert "Temperaturas" not in texto(admin("SystemInformationView")["page"])


def test_medidas_de_verdade_e_o_que_o_sistema_nao_informa(monkeypatch: pytest.MonkeyPatch) -> None:
    servico = SystemServerInformationService
    [ram, *_] = servico.get_memory()
    assert 0 < ram["used"] < ram["total"] and 0 < ram["percent"] < 100
    assert servico.get_disks() and servico.get_process_count() > 1 and servico.get_uptime() > timedelta()
    enderecos = {e.address for placa in psutil.net_if_addrs().values() for e in placa if len(e.address) > 6}
    assert not [e for e in enderecos if e in str(servico.get_network())]

    def sem_suporte(*args: Any, **opcoes: Any) -> Any:
        raise OSError

    monkeypatch.setattr(psutil, "cpu_freq", sem_suporte)
    monkeypatch.setattr(psutil, "disk_usage", sem_suporte)
    monkeypatch.setattr(psutil, "sensors_temperatures", sem_suporte, raising=False)
    assert servico.get_disks() == servico.get_temperatures() == []
    assert servico.get_processors()[0]["frequency"] is None


def test_arquivos_alterados(admin: Navegador, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(AdiantiFileHashGeneratorService, "RAIZ", tmp_path)
    (tmp_path / "app").mkdir()
    (tmp_path / "lib" / "nucleo").mkdir(parents=True)
    (tmp_path / "menu.xml").write_text("<menu/>")
    for nome in ("igual", "muda", "some"):
        (tmp_path / "app" / f"{nome}.py").write_text("a = 1\n")
    assert "python -m arquivos" in texto(admin("SystemFilesDiff")["page"])
    assert registrar_arquivos() == 0
    assert "Nenhum arquivo mudou" in texto(admin("SystemFilesDiff")["page"])

    (tmp_path / "app" / "muda.py").write_text("a = 2\n")
    (tmp_path / "app" / "some.py").unlink()
    (tmp_path / "menu.xml").write_text("<menu></menu>")
    (tmp_path / "lib" / "nucleo" / "novo.py").write_text("")
    (tmp_path / "lib" / "x.egg-info").mkdir()
    (tmp_path / "lib" / "x.egg-info" / "PKG-INFO").write_text("do pip")  # gerado: não entra
    assert AdiantiFileHashGeneratorService.compare() == {
        "app/muda.py": "M",
        "app/some.py": "R",
        "lib/nucleo/novo.py": "N",
        "menu.xml": "M",
    }
    pagina = texto(admin("SystemFilesDiff")["page"])
    assert "app/muda.py" in pagina and "lib/nucleo/novo.py" in pagina and "igual.py" not in pagina
    assert "Adianti 8.7" in pagina

    def buscar(**filtros: str) -> str:
        alvo = destino(admin("SystemFilesDiff", "on_search", static="1", **filtros))
        return texto(admin(alvo["class"], alvo["method"], **alvo["params"])["page"])

    assert "app/some.py" in (removidos := buscar(status="R")) and "app/muda.py" not in removidos
    assert "lib/nucleo/novo.py" in (novos := buscar(file="NOVO")) and "app/muda.py" not in novos
    assert "Nenhum registro" in buscar(status="N", file="muda")


# --- dados do banco --------------------------------------------------------------------------------------


def test_dados_do_banco_mostra_busca_ordena_e_pagina(admin: Navegador) -> None:
    vazio = admin("SystemDataBrowser")
    assert (
        not erros(vazio)
        and "permission.system_users" in texto(vazio)
        and "log.system_sql_log" in texto(vazio)
    )
    tabela = "permission.system_program"
    alvo = destino(admin("SystemDataBrowser", "on_search", table=tabela, search="SQL LOG", static="1"))
    achados = admin(alvo["class"], alvo["method"], **alvo["params"])
    pagina = texto(achados["page"])
    assert "System Sql Log" in pagina and "Welcome View" not in pagina
    primeira = admin("SystemDataBrowser", "on_reload", table=tabela, order="id", direction="desc")
    segunda = admin("SystemDataBrowser", "on_reload", table=tabela, order="id", direction="desc", page="2")
    assert "SystemAuthLogList" in texto(primeira["page"]) and "SystemAuthLogList" not in texto(
        segunda["page"]
    )
    nav = nos(segunda["page"], "TPageNavigation")[0]["props"]
    assert nav["page"] == 2 and nav["count"] == len(PROGRAMAS) - len(DESATIVADOS)
    assert nav["action"]["params"]["table"] == tabela


def test_dados_do_banco_filtra_por_uma_coluna(admin: Navegador) -> None:
    tabela = "permission.system_program"

    def buscar(coluna: str, busca: str, tabela: str = tabela) -> tuple[int, dict[str, Any]]:
        pedido = {"table": tabela, "search": busca, "column": coluna}
        alvo = destino(admin("SystemDataBrowser", "on_search", static="1", **pedido))
        pagina = admin(alvo["class"], alvo["method"], **alvo["params"])["page"]
        navegacao = nos(pagina, "TPageNavigation")[0]["props"]
        return navegacao["count"], navegacao["action"]["params"]

    assert buscar("id", "1") == (1, {"table": tabela, "search": "1", "column": "id"})  # e não o 10 e o 11
    assert buscar("name", "request log")[0] > 1
    assert buscar("controller", "request log")[0] == 0
    # trocou de tabela: a coluna que não existe nela sai do filtro
    assert "column" not in buscar("controller", "admin", "permission.system_users")[1]
    for coluna in ("password", "id; DROP TABLE system_users", "nao_existe"):
        ruim = admin(
            "SystemDataBrowser", "on_reload", table="permission.system_users", search="a", column=coluna
        )
        assert erros(ruim) and "admin@exemplo.com.br" not in texto(ruim)


def test_dados_do_banco_nunca_mostra_nem_procura_segredo(admin: Navegador) -> None:
    with TTransaction.open("permission"):
        hash_da_senha = str(SystemUser(1).password)
        SystemPreference.set_preference("smtp_pass", "cifrado-abc")
    usuarios = admin("SystemDataBrowser", "on_reload", table="permission.system_users")
    assert "admin@exemplo.com.br" in texto(usuarios) and "[REDACTED]" in texto(usuarios)
    assert hash_da_senha not in texto(usuarios)
    # achar pela busca ou ordenar também contaria o segredo, aos poucos
    procura = admin(
        "SystemDataBrowser", "on_reload", table="permission.system_users", search=hash_da_senha[:12]
    )
    assert "admin@exemplo.com.br" not in texto(procura["page"])
    ordem = admin("SystemDataBrowser", "on_reload", table="permission.system_users", order="password")
    assert erros(ordem)
    preferencias = admin("SystemDataBrowser", "on_reload", table="permission.system_preference")
    assert "smtp_pass" in texto(preferencias) and "cifrado-abc" not in texto(preferencias)


@pytest.mark.parametrize(
    "params",
    [
        {"table": "permission.system_users; DROP TABLE system_users"},
        {"table": "permission.sqlite_master"},
        {"table": "outro.system_users"},
        {"table": "../../segredo.x"},
        {"table": ["permission.system_users"]},
        {"table": "permission.system_users", "order": "id; DROP TABLE system_users"},
        {"table": "permission.system_users", "order": "id, (SELECT 1)"},
    ],
)
def test_dados_do_banco_so_aceita_nome_que_existe(admin: Navegador, params: dict[str, Any]) -> None:
    envelope = admin("SystemDataBrowser", "on_reload", **params)
    assert erros(envelope) and "admin@exemplo.com.br" not in texto(envelope)


@pytest.mark.parametrize("pagina", ["-1", "0", "x", "99999999999999999999"])
def test_dados_do_banco_com_pagina_invalida(admin: Navegador, pagina: str) -> None:
    envelope = admin("SystemDataBrowser", "on_reload", table="permission.system_users", page=pagina)
    assert admin.status == 200 and not erros(envelope)


def test_busca_com_aspas_e_so_texto(admin: Navegador) -> None:
    envelope = admin("SystemDataBrowser", "on_reload", table="permission.system_users", search="' OR 1=1 --")
    assert not erros(envelope) and "admin@exemplo.com.br" not in texto(envelope["page"])


# --- quem ainda não entrou -------------------------------------------------------------------------------


def test_cadastro_e_recuperacao_desligados_somem_e_avisam(
    navegador: Navegador, config_do_app: dict[str, Any]
) -> None:
    config_do_app["general"].update(public_view="1", public_entry="LoginForm")
    assert config_do_app["permission"]["user_register"] == "0"  # desligado por padrão
    casca = texto(navegador.casca())
    assert "SystemRegistrationForm" not in casca and "SystemRequestPasswordResetForm" in casca
    cadastro = navegador("SystemRegistrationForm", from_url=True)
    assert not nos(cadastro["page"], "TEntry") and "desligado" in texto(cadastro["page"])
    assert erros(navegador("SystemRegistrationForm", "on_save", login="x", static="1"))

    config_do_app["permission"].update(user_register="1", reset_password="0")
    casca = texto(navegador.casca())
    assert "SystemRegistrationForm" in casca and "SystemRequestPasswordResetForm" not in casca
    assert nos(navegador("SystemRegistrationForm", from_url=True)["page"], "TEntry")
    recuperar = navegador("SystemRequestPasswordResetForm", from_url=True)
    assert not nos(recuperar["page"], "TEntry")
    assert erros(navegador("SystemRequestPasswordResetForm", "on_request", login="admin", static="1"))
    do_email = navegador("SystemPasswordResetForm", "on_load", from_url=True, token="x")
    assert not nos(do_email["page"], "TPassword") and "desligada" in texto(do_email["page"])
    assert "desligada" in texto(navegador("SystemPasswordResetForm", "on_reset", token="x", static="1"))


@pytest.mark.parametrize("nome", ["enx001122334455", "wlx00:11:22:33:44:55", "eth-00-11-22-33-44-55"])
def test_nome_da_placa_nao_traz_o_endereco_fisico(monkeypatch: pytest.MonkeyPatch, nome: str) -> None:
    estado = next(iter(psutil.net_if_stats().values()))
    monkeypatch.setattr(psutil, "net_if_stats", lambda: {nome: estado, "enp0s31f6": estado})
    monkeypatch.setattr(psutil, "net_io_counters", lambda pernic: {})
    nomes = [placa["name"] for placa in SystemServerInformationService.get_network()]
    assert nomes[0].endswith("...") and "11" not in nomes[0]
    assert nomes[1] == "enp0s31f6"
