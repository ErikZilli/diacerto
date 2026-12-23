"""Telas de log, painéis, preferências e perfil, pela rede."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import pytest

from app.control.admin.SystemPreferenceForm import CONTEXTO_DA_SENHA
from app.control.log.SystemAuthLogList import EVENTOS
from app.control.log.SystemSessionVarsView import VARIAVEIS
from app.control.log.SystemSqlLogList import _comando
from app.lib.control.admin.usuarios import EXTRAS
from app.lib.util import registro_de_erros
from app.lib.util.ApplicationTranslator import _t
from app.lib.util.cifra import decifrar
from app.model.admin.SystemPreference import SystemPreference
from app.model.admin.SystemUser import SystemUser
from app.model.log.SystemAuthLog import SystemAuthLog
from app.model.log.SystemChangeLog import SystemChangeLog
from app.model.log.SystemRequestLog import SystemRequestLog
from app.model.log.SystemScheduleLog import SystemScheduleLog
from app.model.log.SystemSqlLog import SystemSqlLog
from app.service.log.acesso import quando
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.relogio import agora
from nucleo.database import TTransaction
from nucleo.widget.chart import TPieChart
from tests.apoio_app import bancos, bancos_vazios
from tests.apoio_telas import (
    Navegador,
    comandos,
    config_do_app,
    destino,
    erros,
    navegador,
    nos,
    textos,
)
from tests.test_app_telas_admin import admin, criar, linhas, usuario, valores

SENHA = "Certa#1234"
LISTAS = (
    "SystemAccessLogList",
    "SystemChangeLogView",
    "SystemSqlLogList",
    "SystemRequestLogList",
    "SystemScheduleLogList",
    "SystemAuthLogList",
)


def pagina(envelope: dict[str, Any]) -> str:
    return json.dumps(envelope["page"], ensure_ascii=False)


@pytest.fixture
def registros(admin: Navegador) -> int:
    """Uma requisição com dois comandos e uma tarefa que falhou."""
    with TTransaction.open("log"):
        pedido = SystemRequestLog.create(
            {
                **quando(),
                "login": "admin",
                "class_name": "SystemUserList",
                "class_method": "on_reload",
                "endpoint": "web",
                "request_duration": 120,
                "session_id": "s1",
                "request_body": '{"nome": "Bia"}',
                "request_headers": "{cortado",
            }
        )
        for sql in ("INSERT INTO produto VALUES (1)", "DELETE FROM produto"):
            SystemSqlLog.create(
                {**quando(), "login": "admin", "sql_command": sql, "request_id": str(pedido.id)}
            )
        SystemSqlLog.create({**quando(), "login": "bia", "sql_command": "UPDATE produto SET a = 1"})
        SystemScheduleLog.create(
            {"title": "Backup", "class_name": "A", "method": "b", "status": "N", "message": "Sem espaço"}
        )
        mudanca = {"tablename": "produto", "pkvalue": "1", "operation": "created", "columnname": "nome"}
        SystemChangeLog.create({**quando(), **mudanca, "session_id": "s1", "log_trace": "#0 x.py(1)"})
        SystemAuthLog.create({**quando(), "event": "login_blocked", "access_ip": "10.0.0.9"})
        return int(pedido.id)


@pytest.mark.parametrize("lista", LISTAS)
def test_lista_de_log_abre_filtra_e_nao_apaga(admin: Navegador, registros: int, lista: str) -> None:
    aberta = admin(lista)
    assert linhas(aberta) and not erros(aberta)
    antes = len(linhas(aberta))
    for metodo in ("on_delete", "delete", "delete_collection", "on_delete_collection"):
        assert erros(admin(lista, metodo, id="1", key="1", selected=["1"])), metodo
    assert len(linhas(admin(lista))) == antes
    assert not erros(admin(lista, "on_show_curtain_filters"))
    assert comandos(admin(lista, "on_export_csv", static="1"), "redirect")


def test_filtro_por_periodo(admin: Navegador, registros: int) -> None:
    agora_ = agora().strftime("%d/%m/%Y %H:%M")
    assert len(linhas(admin("SystemSqlLogList", "on_search", start_date="01/01/2020 00:00"))) >= 3
    assert not linhas(admin("SystemSqlLogList", "on_search", end_date="01/01/2020 00:00"))
    # o minuto de agora entra inteiro
    assert len(linhas(admin("SystemSqlLogList", "on_search", end_date=agora_, login="bia"))) == 1


def test_da_requisicao_aos_comandos_dela(admin: Navegador, registros: int) -> None:
    lista = admin("SystemRequestLogList")
    assert "SystemUserList::on_reload()" in pagina(lista)
    sql = linhas(admin("SystemSqlLogList", "filter_request", request_id=str(registros)))
    assert len(sql) == 2
    detalhe = admin("SystemRequestLogView", "on_load", id=str(registros))
    assert "Bia" in pagina(detalhe) and "{cortado" in pagina(detalhe)
    assert erros(admin("SystemRequestLogView", "on_load", id="999999"))


def test_do_acesso_as_alteracoes_da_sessao(admin: Navegador, registros: int) -> None:
    acesso = linhas(admin("SystemAccessLogList"))[0]
    parametros = [a["params"] for a in json.loads(json.dumps(acesso))["actions"] if a]
    sessao = parametros[0]["session_id"]
    assert len(sessao) == 64
    assert not linhas(admin("SystemChangeLogView", "filter_session", session_id=sessao))
    mudancas = admin("SystemChangeLogView", "filter_session", session_id="s1")
    assert linhas(mudancas) and "criado" in pagina(mudancas)


def test_painel_de_logs(admin: Navegador, registros: int) -> None:
    painel = admin("SystemLogDashboard")
    numeros = [no["props"]["value"] for no in nos(painel["page"], "TNumericIndicator")]
    assert numeros[0] >= 1 and numeros[1:3] == [1, 120] and numeros[3] >= 3
    assert "Métodos mais lentos" in pagina(painel) and "120,00" in pagina(painel)


def test_log_de_seguranca_mostra_quem_fez(admin: Navegador, registros: int) -> None:
    id = criar("bia")
    with TTransaction.open("permission"):
        SystemUser.where("id", "=", id).set("otp_secret", "segredo").update()
    admin("SystemUserList", "on_unlock", id=id)  # o administrador desliga as duas etapas da pessoa
    achados = linhas(admin("SystemAuthLogList", "on_search", event="two_factor_off"))
    assert len(achados) == 1
    celulas = achados[0]["cells"]
    assert (celulas["system_user_id"], celulas["by_user_id"]) == ("bia", "admin")
    assert "Entrada bloqueada" in pagina(admin("SystemAuthLogList", "on_clear_filters"))


def test_paineis_sem_registro_nenhum(admin: Navegador) -> None:
    assert "TNumericIndicator" in pagina(admin("SystemLogDashboard"))
    administracao = admin("SystemAdministrationDashboard")
    assert [no["props"]["value"] for no in nos(administracao["page"], "TNumericIndicator")][0] == 1


def test_variaveis_da_sessao_sem_segredo(admin: Navegador) -> None:
    tela = pagina(admin("SystemSessionVarsView"))
    assert "'admin'" in tela and "password_mark" not in tela


def test_so_o_administrador_ve_os_logs(navegador: Navegador) -> None:
    criar("bia")
    navegador.entrar("bia", SENHA)
    navegador.casca()
    outras = ("SystemRequestLogView", "SystemLogDashboard", "SystemPHPErrorLogView", "SystemSessionVarsView")
    for classe in (*LISTAS, *outras, "SystemAdministrationDashboard"):
        navegador(classe)
        assert navegador.status == 403, classe


def test_log_de_erros(admin: Navegador, config_do_app: dict[str, Any], tmp_path: Path) -> None:
    config_do_app["general"]["error_log"] = str(tmp_path / "erros.log")
    assert "Nenhum erro" in pagina(admin("SystemPHPErrorLogView"))
    raiz, antigos = logging.getLogger(), list(logging.getLogger().handlers)
    uvicorn = logging.getLogger("uvicorn")
    try:
        registro_de_erros.ligar()
        registro_de_erros.ligar()  # de novo não duplica
        logging.getLogger("app.teste").info("isto não entra")
        logging.getLogger("app.teste").warning("primeiro <b>aviso</b>")
        try:
            raise ValueError("quebrou")
        except ValueError:
            logging.getLogger("app.teste").exception("segundo")
        lidos = registro_de_erros.ultimos()
        assert [erro["type"] for erro in lidos] == ["ERROR", "WARNING"]
        assert "Traceback" in lidos[0]["message"] and lidos[0]["message"].endswith("ValueError: quebrou")
        assert "primeiro <b>aviso</b>" in pagina(admin("SystemPHPErrorLogView"))
    finally:
        for registro in (raiz, uvicorn):
            for escritor in [h for h in registro.handlers if h.get_name() == registro_de_erros._NOME]:
                registro.removeHandler(escritor)
                escritor.close()
    assert raiz.handlers == antigos


# --- preferências ----------------------------------------------------------------------------------------


def test_preferencias_nao_devolvem_a_senha(admin: Navegador, config_do_app: dict[str, Any]) -> None:
    dados = {"mail_from": "a@exemplo.com.br", "smtp_auth": "1", "smtp_port": "465", "smtp_user": "a"}
    assert not erros(admin("SystemPreferenceForm", "on_save", **dados, smtp_pass="Segredo#99"))
    with TTransaction.open("permission"):
        gravada = str(SystemPreference.get_preference("smtp_pass"))
    assert "Segredo" not in gravada and decifrar(gravada, CONTEXTO_DA_SENHA) == "Segredo#99"
    aberta = admin("SystemPreferenceForm", "on_edit")
    assert "a@exemplo.com.br" in pagina(aberta) and gravada not in pagina(aberta)
    admin("SystemPreferenceForm", "on_save", **dados, smtp_pass="")  # em branco mantém
    with TTransaction.open("permission"):
        assert SystemPreference.get_preference("smtp_pass") == gravada
    admin("SystemPreferenceForm", "on_save", **{**dados, "smtp_auth": "0"})
    with TTransaction.open("permission"):
        assert not SystemPreference.get_preference("smtp_pass")
    ruim = admin("SystemPreferenceForm", "on_save", mail_from="nada", smtp_port="x")
    assert {"mail_from", "smtp_port"} <= set(ruim["errors"]["fields"])


def test_termo_novo_pede_aceite_de_novo(admin: Navegador) -> None:
    def aceite() -> Any:
        return usuario(1).accepted_term_policy

    admin("SystemPreferenceForm", "on_save", term_policy="<p>Um</p>")
    with TTransaction.open("permission"):
        SystemUser.where("id", "=", 1).set("accepted_term_policy", "Y").update()
    admin("SystemPreferenceForm", "on_save", term_policy="<p>Um</p>", mail_from="a@exemplo.com.br")
    assert aceite() == "Y"
    admin("SystemPreferenceForm", "on_save", term_policy="<p>Dois</p>")
    assert aceite() == "N"


# --- perfil ----------------------------------------------------------------------------------------------


@pytest.fixture
def bia(navegador: Navegador) -> Navegador:
    criar("bia")
    navegador.entrar("bia", SENHA)
    navegador.casca()
    return navegador


def da_bia() -> SystemUser:
    with TTransaction.open("permission"):
        achada = SystemUser.new_from_login("bia")
    assert achada is not None
    return achada


def test_perfil_muda_so_a_propria_pessoa(bia: Navegador) -> None:
    assert "bia@exemplo.com.br" in pagina(bia("SystemProfileView", "on_load"))
    assert valores(bia("SystemProfileForm", "on_edit"))["login"] == "bia"
    dados = {"id": "1", "login": "admin", "active": "N", "name": "Bia Nova", "email": "bia@exemplo.com.br"}
    feito = bia("SystemProfileForm", "on_save", **dados, phone="48 9999")
    assert not erros(feito) and destino(feito)["class"] == "SystemProfileView"
    salva = da_bia()
    assert (salva["name"], salva.phone, salva.active) == ("Bia Nova", "48 9999", "Y")
    assert usuario(1)["name"] != "Bia Nova"
    assert bia.casca()["user"]["name"] == "Bia Nova"


def test_email_e_senha_pedem_a_senha_atual(bia: Navegador) -> None:
    novas = {"password1": "Outra#2233", "password2": "Outra#2233"}
    certo = {"name": "Bia", "email": "bia@exemplo.com.br"}
    antes = da_bia()
    assert erros(bia("SystemProfileForm", "on_save", **{**certo, "email": "ladrao@exemplo.com.br"}))
    assert erros(bia("SystemProfileForm", "on_save", **certo, **novas, current_password="errada"))
    assert (da_bia().email, da_bia().password) == (antes.email, antes.password)
    trocado = {**certo, "email": "nova@exemplo.com.br", **novas, "current_password": SENHA}
    assert not erros(bia("SystemProfileForm", "on_save", **trocado))
    assert da_bia().email == "nova@exemplo.com.br" and da_bia().password != antes.password
    assert not erros(bia("SystemProfileView", "on_load")) and bia.status == 200  # continua dentro


def test_email_de_outra_pessoa_nao_entra(bia: Navegador) -> None:
    criar("ana")
    dados = {"name": "Bia", "email": "ana@exemplo.com.br", "current_password": SENHA}
    assert "Já existe" in textos(bia("SystemProfileForm", "on_save", **dados))


def test_liga_e_desliga_as_duas_etapas(bia: Navegador, monkeypatch: pytest.MonkeyPatch) -> None:
    assert erros(bia("SystemProfile2FAForm", "on_begin", current_password="errada"))
    inicio = bia("SystemProfile2FAForm", "on_begin", current_password=SENHA)
    assert nos(inicio["page"], "TQRCodeDisplay")[0]["props"]["value"].startswith("otpauth://")
    assert erros(bia("SystemProfile2FAForm", "on_enable", code="000000"))
    assert not da_bia().otp_secret
    monkeypatch.setattr("app.lib.util.totp.passo_do_codigo", lambda segredo, codigo, ts: int(codigo))
    assert not erros(bia("SystemProfile2FAForm", "on_enable", code="111111"))
    assert da_bia().otp_secret
    assert nos(bia("SystemProfile2FAForm", "on_load")["page"], "TEntry")
    assert not erros(bia("SystemProfile2FAForm", "on_disable", code="222222"))
    assert not da_bia().otp_secret


def test_textos_montados_em_tabela_tambem_tem_traducao(config_do_app: dict[str, Any]) -> None:
    AdiantiCoreTranslator.set_language("pt")
    avulsos = [*VARIAVEIS.values(), *(rotulo for _, rotulo in EXTRAS), "created", "changed", "deleted"]
    avulsos += [texto for texto, _ in EVENTOS.values()]
    assert not [texto for texto in avulsos if _t(texto) == texto]


def test_comando_colorido_nao_perde_nem_inventa_texto() -> None:
    comando = "UPDATE produto SET nome = 'D''Ávila SELECT', preco = 10.5 WHERE id = 3"
    no = _comando(comando).show()
    assert no is not None
    selo, _, *pedacos = no["children"]
    assert selo["children"] == ["UPDATE"]
    assert "".join(p if isinstance(p, str) else p["children"][0] for p in pedacos) == comando
    cores = {p["children"][0]: p["props"]["attributes"]["class"] for p in pedacos if not isinstance(p, str)}
    assert cores == {
        "UPDATE": "cod-palavra",
        "SET": "cod-palavra",
        "'D''Ávila SELECT'": "cod-texto",
        "10.5": "cod-numero",
        "WHERE": "cod-palavra",
        "3": "cod-numero",
    }
    enorme = _comando("SELECT 1 " * 50_000).show()
    assert enorme is not None and len(enorme["children"]) < 500


def test_paletas_da_origem_valem_nos_graficos(config_do_app: dict[str, Any]) -> None:
    grafico = TPieChart()
    for nome, primeira in (("palette1", "#91afec"), ("palette2", "#33c4b7"), ("palette4", "#7a9bbc")):
        grafico.set_palette(nome)
        assert grafico.get_colors()[0] == primeira and len(grafico.get_colors()) == 50
