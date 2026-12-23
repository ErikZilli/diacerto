"""Serviços de log, ganchos, agendamento e linha de comando do template."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from app.model.admin.SystemGroup import SystemGroup
from app.model.admin.SystemUser import SystemUser
from app.model.apoio import transacao
from app.model.communication.schedule.SystemSchedule import SystemSchedule
from app.model.communication.SystemMailOutbox import SystemMailOutbox
from app.model.log.SystemAccessNotificationLog import SystemAccessNotificationLog
from app.model.log.SystemRequestLog import SystemRequestLog
from app.model.log.SystemScheduleLog import SystemScheduleLog
from app.model.log.SystemSqlLog import SystemSqlLog
from app.service.jobs.MyExampleJob import MyExampleJob
from app.service.log.SystemAccessLogService import SystemAccessLogService
from app.service.log.SystemAccessNotificationLogService import SystemAccessNotificationLogService as Avisos
from app.service.log.SystemRequestLogService import SystemRequestLogService
from app.service.log.SystemSqlLogService import SystemSqlLogService
from app.service.system.SystemHookService import SystemHookService
from app.service.system.SystemScheduleService import SystemScheduleService, na_hora
from nucleo.core import AdiantiApplicationConfig, NucleoError
from nucleo.core.contexto import requisicao_atual
from nucleo.database import TConnection, TTransaction
from nucleo.registry import TSession
from tests.apoio_app import APP, bancos, bancos_vazios

pytestmark = pytest.mark.usefixtures("bancos", "relogio")


def config(secao: str, **dados: Any) -> None:
    AdiantiApplicationConfig.get().setdefault(secao, {}).update(dados)


def test_acessos_por_dia(relogio: Any) -> None:
    for momento in ("2026-11-30", "2026-12-01", "2026-12-31", "2026-12-31", "2027-01-01"):
        relogio.momento = datetime.fromisoformat(f"{momento} 23:59:59")
        SystemAccessLogService.register_login(True, "admin")
    relogio.momento = datetime(2026, 12, 15)
    assert SystemAccessLogService.get_stats_by_day() == {"01": 1, "31": 2}


def test_requisicao_sem_segredo_nenhum() -> None:
    requisicao = requisicao_atual()
    requisicao.http_method, requisicao.ip = "POST", "10.0.0.1"
    requisicao.url = "https://app.exemplo.com.br:8443/engine"
    requisicao.query_string = "class=ClienteForm&method=on_login&token=SEGREDO&id=1"
    requisicao.headers = {
        "User-Agent": "Firefox",
        "Cookie": "nucleo_sessao=SEGREDO",
        "Authorization": "SEGREDO",
        "X-Csrf-Token": "SEGREDO",
    }
    requisicao.params = {
        "class": "ClienteForm",
        "method": "on_login",
        "login": "ana",
        "password": "SEGREDO",
        "linhas": [{"senha_nova": "SEGREDO", "nome": "Açaí"}],
        "signed": "SEGREDO",
        "two_factor": "SEGREDO",
        "token": {"a": "SEGREDO"},
        "obs": "x" * 30_000,
    }
    codigo = SystemRequestLogService.register("web", 0.1234)
    with TTransaction.open("log"):
        registro = SystemRequestLog(int(codigo))
        assert "SEGREDO" not in str(registro.to_array())
        assert (registro.http_host, registro.server_port) == ("app.exemplo.com.br", "8443")
        assert registro.request_uri == "/engine?class=ClienteForm&method=on_login&token=*****&id=1"
        assert (registro.request_duration, registro.access_ip, registro.class_method) == (
            123,
            "10.0.0.1",
            "on_login",
        )
        assert json.loads(registro.request_headers) == {"User-Agent": "Firefox"}
        assert '"nome": "Açaí"' in registro.request_body and len(registro.request_body) == 20_000
        assert registro.session_id != TSession.get_id()


def test_requisicao_da_linha_de_comando_e_host_invalido() -> None:
    SystemRequestLogService.register("cli")
    requisicao_atual().http_method = "GET"
    requisicao_atual().url = "http://x:porta/engine"
    SystemRequestLogService.register()
    with TTransaction.open("log"):
        cli, web = SystemRequestLog.order_by("id").load()
    assert (cli.request_method, cli.http_host, cli.session_id) == ("CLI", "cli", None)
    assert (web.http_host, web.server_port or "") == ("x", "")


def ligar_log_de_sql() -> None:
    info = TConnection.get_database_info("permission")
    assert info is not None
    TConnection.set_database_info("permission", {**info, "slog": "SystemSqlLogService"})


def test_log_de_sql() -> None:
    ligar_log_de_sql()
    TSession.set_value("login", "ana")
    with TTransaction.open("permission"):
        grupo = SystemGroup.create({"name": "Vendas"})
        SystemUser.create({"name": "Bia", "login": "bia", "password": "SEGREDO", "otp_secret": "SEGREDO"})
        grupo.delete()
    with TTransaction.open("log"):
        linhas = SystemSqlLog.order_by("id").load()
    tipos = [linha.statement_type for linha in linhas]
    assert tipos[:2] == ["INSERT", "INSERT"] and tipos[-1] == "DELETE" and "SELECT" not in tipos
    assert "Vendas" in linhas[0].sql_command and "SEGREDO" not in str([n.sql_command for n in linhas])
    assert (linhas[0].database_name, linhas[0].login, linhas[0].php_sapi) == ("permission", "ana", "cli")
    assert len({linha.transaction_id for linha in linhas}) == 1 and linhas[0].request_id


def test_log_de_sql_com_os_bancos_em_um_so(bancos: Any) -> None:
    """Abrir outra transação no mesmo arquivo travaria o SQLite."""
    info = TConnection.get_database_info("log")
    assert info is not None
    TConnection.set_database_info("communication", info)
    with TTransaction.open("communication"):
        with transacao("log"):
            assert TTransaction.get_database() == "communication"
        TTransaction.set_logger(SystemSqlLogService())
        TTransaction.log("UPDATE x SET y = 1")
        assert SystemSqlLog.count() == 1


# --- aviso de acesso -----------------------------------------------------------------------------------


def test_aviso_de_acesso() -> None:
    TSession.set_value("login", "ana")
    TSession.set_value("usermail", "ana@x.com")
    Avisos.register_login()
    config("general", notification_login="1", title="Diacerto")
    assert Avisos.send_notification_login() == 0
    requisicao_atual().ip = "10.0.0.1"
    Avisos.register_login()
    TSession.set_value("usermail", "invalido")
    Avisos.register_login()
    with pytest.raises(NucleoError, match="origem não configurado"):
        Avisos.send_notification_login()
    with TTransaction.open("log"):
        assert SystemAccessNotificationLog.count() == 2  # falhou: continua na fila
    with TTransaction.open("permission"):
        from app.model.admin.SystemPreference import SystemPreference

        SystemPreference.set_preference("mail_from", "sistema@x.com")
    assert Avisos.send_notification_login() == 1
    with TTransaction.open("log"):
        assert SystemAccessNotificationLog.count() == 0
    with TTransaction.open("communication"):
        [email] = SystemMailOutbox.all()
    assert "Diacerto" in email.body and email.body_type == "html"
    for valor in ("ana", "22/12/2026 10:30", "10.0.0.1"):
        assert f'<td align="left">{valor}</td>' in email.body


# --- ganchos -------------------------------------------------------------------------------------------


@pytest.fixture
def classe_da_aplicacao(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> list[Any]:
    import sys
    import types

    chamadas: list[Any] = []
    from nucleo.core import AdiantiApplicationLoader
    from nucleo.service import AdiantiJob

    class Tarefa(AdiantiJob):
        @staticmethod
        def run(param: Any) -> None:
            chamadas.append(("run", TSession.get_value("login"), dict(param)))
            TSession.set_value("login", "sobra")

        @staticmethod
        def falhar(param: Any) -> None:
            TTransaction.open("log")  # esquecida aberta
            raise ValueError("deu ruim")

    class Comum:
        @staticmethod
        def run(param: Any) -> None:
            chamadas.append("não podia")

    Tarefa.__module__ = Comum.__module__ = "tarefas_de_teste"
    sys.modules["tarefas_de_teste"] = types.ModuleType("tarefas_de_teste")
    original = AdiantiApplicationLoader.autoload
    extras = {"Tarefa": Tarefa, "Comum": Comum}
    monkeypatch.setattr(AdiantiApplicationLoader, "autoload", lambda nome: extras.get(nome) or original(nome))
    return chamadas


def test_ganchos(classe_da_aplicacao: list[Any]) -> None:
    SystemHookService.on_after_login()
    config(
        "hooks", after_login=["Tarefa.run"], after_user_creation=["Tarefa.run"], before_logout=["Nada.run"]
    )
    TSession.set_value("login", "admin")
    SystemHookService.on_after_login()
    with TTransaction.open("permission"):
        bia = SystemUser.create({"name": "Bia", "login": "bia"})
    TSession.set_value("login", "admin")
    SystemHookService.on_after_user_creation(bia)
    assert classe_da_aplicacao == [("run", "admin", {}), ("run", "bia", {})]
    assert TSession.get_value("login") == "admin"
    with pytest.raises(NucleoError, match="Nada.run"):
        SystemHookService.on_before_logout()


# --- agenda --------------------------------------------------------------------------------------------


def agendar(classe: str = "MyExampleJob", metodo: str = "run", tipo: str = "F", **dados: Any) -> Any:
    with TTransaction.open("communication"):
        return SystemSchedule.create(
            {
                "title": classe,
                "class_name": classe,
                "method": metodo,
                "schedule_type": tipo,
                "active": "Y",
                **dados,
            }
        )


@pytest.mark.parametrize(
    ("tipo", "dados", "certo", "errado"),
    [
        ("M", {"monthday": "05", "hour": "08", "minute": "10"}, "2026-12-05 08:10", "2026-12-06 08:10"),
        (
            "W",
            {"weekday": "1", "hour": "08", "minute": "10"},
            "2026-12-20 08:10",
            "2026-12-21 08:10",
        ),  # domingo
        ("W", {"weekday": "7", "hour": "8 ", "minute": "10"}, "2026-12-19 08:10", "2026-12-20 08:10"),
        ("D", {"hour": "00", "minute": "00"}, "2026-12-20 00:00", "2026-12-20 01:00"),
        ("H", {"minute": "15"}, "2026-12-20 23:15", "2026-12-20 23:16"),
        ("F", {}, "2026-12-20 23:55", "2026-12-20 23:56"),
    ],
)
def test_hora_da_tarefa(tipo: str, dados: dict[str, str], certo: str, errado: str) -> None:
    agendar(tipo=tipo, **dados)
    with TTransaction.open("communication"):
        tarefa = SystemSchedule.first()
    assert na_hora(tarefa, datetime.fromisoformat(certo))
    assert not na_hora(tarefa, datetime.fromisoformat(errado))


def test_tarefa_incompleta_nunca_roda() -> None:
    for tipo in ("D", "X", None):
        assert not na_hora(agendar(tipo=tipo), datetime(2026, 12, 22))  # type: ignore[arg-type]


def test_agenda(relogio: Any, classe_da_aplicacao: list[Any]) -> None:
    TSession.set_value("login", "quem chamou")
    for classe, metodo in (("Tarefa", "falhar"), ("Comum", "run"), ("Nada", "run"), ("Tarefa", "run")):
        agendar(classe, metodo)
    agendar("Tarefa", active="N")
    agendar("Tarefa", tipo="D", hour="11", minute="30")
    assert SystemScheduleService.run({"a": "1"}) == 4
    assert SystemScheduleService.run() == 0  # o segundo agendador do mesmo minuto não repete
    assert classe_da_aplicacao == [("run", None, {"a": "1"})]
    assert TSession.get_value("login") == "quem chamou" and TTransaction.get() is None
    relogio.momento += timedelta(hours=1)
    assert SystemScheduleService.run() == 5
    with TTransaction.open("log"):
        registros = SystemScheduleLog.order_by("id").load()[:4]
    assert [(r.status, r.message) for r in registros] == [
        ("N", "deu ruim"),
        ("N", "A classe Comum não é uma tarefa agendável"),
        ("N", "A classe Nada não é uma tarefa agendável"),
        ("Y", None),
    ]


def test_tarefa_de_exemplo() -> None:
    with TTransaction.open("permission"):
        SystemUser.create({"name": "A", "login": "a", "active": "Y"})
        SystemUser.create({"name": "B", "login": "b", "active": "N"})
    assert MyExampleJob.run() == 1


# --- linha de comando ----------------------------------------------------------------------------------


def test_linha_de_comando(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    import comando
    import partida
    from app.service.auth.ApplicationAuthenticationService import ApplicationAuthenticationService
    from nucleo.core.adianti_core_application import AdiantiCoreApplication

    assert comando.main([]) == 2
    monkeypatch.setenv("DIACERTO_SEED", "s" * 32)
    partida.iniciar()
    try:
        regra = AdiantiCoreApplication.get_action_verification()
        assert regra == ApplicationAuthenticationService.check_action
        assert AdiantiCoreApplication._session_verification == ApplicationAuthenticationService.check_session
        capsys.readouterr()
        assert comando.main(["class=MyExampleJob&method=run"]) == 0
        assert capsys.readouterr().out == "0\n"
        assert comando.main(["class=NaoExiste&method=run"]) == 1
        assert "NaoExiste" in capsys.readouterr().err
    finally:
        AdiantiCoreApplication.set_action_verification(None)
        AdiantiCoreApplication.set_session_verification(None)


def test_nenhum_servico_do_sistema_e_liberado_pela_rede() -> None:
    """Serviço não é tela: só entraria em `programs` por engano, e aí qualquer método rodaria."""
    from app.database.dados_iniciais import PROGRAMAS

    servicos = {arquivo.stem for arquivo in (APP / "service").rglob("*.py")}
    assert not servicos & {classe for _, _, classe in PROGRAMAS}
