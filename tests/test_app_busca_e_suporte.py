"""Busca de programas na barra do topo, chamado de suporte e o endereço que recarrega permissões."""

from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from app.lib.util.MailService import MailService
from app.model.admin.SystemPreference import SystemPreference
from app.model.admin.SystemProgram import SystemProgram
from app.model.admin.SystemUser import SystemUser
from app.model.communication.SystemMailOutbox import SystemMailOutbox
from app.model.log.SystemRequestLog import SystemRequestLog
from nucleo.core.relogio import agora
from nucleo.database import TTransaction
from tests.apoio_app import bancos, bancos_vazios
from tests.apoio_telas import Navegador, comandos, config_do_app, destino, erros, navegador, nos, textos
from tests.test_app_telas_admin import SENHA, admin, criar

CHAMADO = {"subject": "Não imprime", "message": "<p>A impressora <b>parou</b>.</p><script>x()</script>"}


@pytest.fixture
def pessoa(navegador: Navegador) -> Navegador:
    criar("bia")
    navegador.entrar("bia", SENHA)
    navegador.casca()
    return navegador


def preferir(**valores: str) -> None:
    with TTransaction.open("permission"):
        for nome, valor in valores.items():
            SystemPreference.set_preference(nome, valor)


def caixa_de_saida() -> list[Any]:
    with TTransaction.open("communication"):
        return SystemMailOutbox.order_by("id").load()


def programas_da_busca(nav: Navegador) -> dict[str, str]:
    [campo] = nos(nav.casca()["toolbar"], "TUniqueSearch")
    return dict(campo["props"]["items"])


# --- SearchBox -------------------------------------------------------------------------------------------


def test_busca_mostra_so_o_que_esta_no_menu_e_a_pessoa_abre(pessoa: Navegador) -> None:
    programas = programas_da_busca(pessoa)
    assert programas["SystemMessageList"] == "Mensagens"
    assert not {"SystemUserList", "SystemMessageForm", "LoginForm"} & set(programas)
    assert list(programas.values()) == sorted(programas.values())


def test_busca_do_administrador_e_opcao_que_desliga(admin: Navegador, config_do_app: dict[str, Any]) -> None:
    assert programas_da_busca(admin)["SystemUserList"] == "Usuários"
    config_do_app["template"]["navbar"]["has_program_search"] = "0"
    assert not nos(admin.casca()["toolbar"], "TUniqueSearch")


def test_escolher_abre_a_tela_e_limpa_o_campo(pessoa: Navegador) -> None:
    envelope = pessoa("SearchBox", "load_program", input="SystemMessageList", static="1")
    assert destino(envelope)["class"] == "SystemMessageList"
    [limpar] = comandos(envelope, "field_state")
    assert (limpar["form"], limpar["field"], limpar["state"]) == ("search_box", "input", "clear")
    assert not pessoa("SearchBox", "load_program", input="", static="1")["commands"]


@pytest.mark.parametrize("classe", ["SystemUserList", "SystemMessageForm", "NaoExiste", "../x"])
def test_busca_nao_leva_aonde_a_pessoa_nao_pode(pessoa: Navegador, classe: str) -> None:
    envelope = pessoa("SearchBox", "load_program", input=classe, static="1")
    assert pessoa.status == 403 and not comandos(envelope, "load_page")


def test_perder_o_programa_tira_da_busca_na_hora(pessoa: Navegador) -> None:
    assert "SystemMessageList" in programas_da_busca(pessoa)
    with TTransaction.open("permission") as conn:
        tela = SystemProgram.find_by_controller("SystemMessageList")
        assert tela is not None
        conn.prepare("DELETE FROM system_group_program WHERE system_program_id = ?").execute([tela.id])
    assert "SystemMessageList" not in programas_da_busca(pessoa)
    pessoa("SearchBox", "load_program", input="SystemMessageList", static="1")
    assert pessoa.status == 403


# --- SystemPermissionController ----------------------------------------------------------------------------


def test_recarregar_permissoes_pelo_endereco_proprio(pessoa: Navegador) -> None:
    envelope = pessoa("SystemPermissionController", "reload_permissions", static="1")
    assert not erros(envelope) and destino(envelope)["class"] == "EmptyPage"  # sem tela inicial


@pytest.mark.parametrize(
    ("classe", "metodo"),
    [("SystemPermissionController", "reload_permissions"), ("SearchBox", "load_program"), ("SearchBox", "")],
)
def test_sem_entrar_nao_abre(navegador: Navegador, classe: str, metodo: str) -> None:
    navegador.casca()
    envelope = navegador(classe, metodo, input="SystemUserList", static="1")
    assert navegador.status in (401, 403) and not nos(envelope["page"], "TUniqueSearch")
    assert "toolbar" not in navegador.casca()


def test_nao_sao_programas_para_cadastrar(admin: Navegador) -> None:
    formulario = json.dumps(admin("SystemProgramForm"))
    assert "SearchBox" not in formulario and "SystemPermissionController" not in formulario


# --- SystemSupportForm -------------------------------------------------------------------------------------


def tem_suporte(nav: Navegador) -> bool:
    return "Abrir chamado" in [item["label"] for item in nav.casca()["user"]["menu"]]


def test_chamado_so_aparece_com_o_endereco_e_a_opcao(
    pessoa: Navegador, config_do_app: dict[str, Any]
) -> None:
    assert not tem_suporte(pessoa)
    preferir(mail_support="suporte@exemplo.com.br")
    assert tem_suporte(pessoa)
    config_do_app["template"]["navbar"]["has_support_form"] = "0"
    assert not tem_suporte(pessoa)


def test_chamado_vira_email_simulado_com_quem_pediu(pessoa: Navegador) -> None:
    preferir(mail_support="suporte@exemplo.com.br", mail_from="sistema@exemplo.com.br")
    envelope = pessoa("SystemSupportForm", "on_send", **CHAMADO, static="1")
    assert not erros(envelope) and "Mensagem enviada" in textos(envelope)
    [email] = caixa_de_saida()
    assert json.loads(email.recipients) == ["suporte@exemplo.com.br"]
    assert (email.subject, email.body_type) == ("Não imprime", "html")
    assert "Bia (bia)" in email.body and "bia@exemplo.com.br" in email.body
    assert "<b>parou</b>" in email.body and "<script" not in email.body


def test_nome_de_quem_pede_nao_vira_html(pessoa: Navegador) -> None:
    preferir(mail_support="suporte@exemplo.com.br", mail_from="sistema@exemplo.com.br")
    with TTransaction.open("permission"):
        bia = SystemUser.new_from_login("bia")
        assert bia is not None
        bia["name"] = "<img src=x onerror=y>"
        bia.store()
    pessoa("SystemPermissionController", "reload_permissions", static="1")
    pessoa("SystemSupportForm", "on_send", **CHAMADO, static="1")
    [email] = caixa_de_saida()
    assert "<img" not in email.body and "&lt;img" in email.body


@pytest.mark.parametrize(
    ("preferencias", "dados", "aviso"),
    [
        ({}, CHAMADO, "Nenhum e-mail de suporte configurado"),
        ({"mail_support": "s@exemplo.com.br"}, CHAMADO, "E-mail de origem"),
        ({"mail_support": "s@exemplo.com.br"}, {**CHAMADO, "subject": ""}, "Assunto"),
        ({"mail_support": "s@exemplo.com.br"}, {**CHAMADO, "message": ""}, "Mensagem"),
        ({"mail_support": "s@exemplo.com.br"}, {**CHAMADO, "subject": "a" * 201}, "Assunto"),
    ],
)
def test_chamado_recusado_nao_manda_nada(
    pessoa: Navegador, preferencias: dict[str, str], dados: dict[str, str], aviso: str
) -> None:
    preferir(mail_from="", **preferencias)
    envelope = pessoa("SystemSupportForm", "on_send", **dados, static="1")
    assert erros(envelope) and aviso in json.dumps(envelope, ensure_ascii=False)
    assert not caixa_de_saida()


def test_anexo_do_chamado_vai_e_nao_sobra_no_servidor(pessoa: Navegador, config_do_app: Any) -> None:
    preferir(mail_support="suporte@exemplo.com.br")
    envio = _enviar(pessoa)
    dados = {**CHAMADO, "attachments": [envio]}
    # sem remetente o e-mail não sai, e o anexo continua valendo para a próxima tentativa
    assert erros(pessoa("SystemSupportForm", "on_send", **dados, static="1"))
    preferir(mail_from="sistema@exemplo.com.br")
    assert not erros(pessoa("SystemSupportForm", "on_send", **dados, static="1"))
    [email] = caixa_de_saida()
    assert json.loads(email.attachments) == [{"name": "foto.txt", "size": 7}]
    assert not list(Path(config_do_app["files"]["upload_dir"]).glob("*.dados"))
    pessoa("SystemSupportForm", "on_send", **dados, static="1")  # o mesmo envio não serve duas vezes
    assert len(caixa_de_saida()) == 1


def _enviar(nav: Navegador, conteudo: bytes = b"impress") -> dict[str, str]:
    [campo] = nos(nav("SystemSupportForm")["page"], "TMultiFile")
    resposta = nav.cliente.post(
        f"/engine/upload?class={campo['props']['service']['class']}",
        data={"name": "attachments", "params": json.dumps(campo["props"]["service"]["params"])},
        files={"file": ("foto.txt", conteudo)},
        headers={"X-Requested-With": "nucleo", "X-CSRF-Token": nav.csrf},
    )
    envio: dict[str, str] = resposta.json()["data"]
    return envio


def test_texto_do_chamado_nao_vai_para_o_log(pessoa: Navegador, config_do_app: dict[str, Any]) -> None:
    config_do_app["general"]["request_log"] = "1"
    preferir(mail_support="suporte@exemplo.com.br", mail_from="sistema@exemplo.com.br")
    pessoa("SystemSupportForm", "on_send", **CHAMADO, static="1")
    with TTransaction.open("log"):
        [linha] = [r for r in SystemRequestLog.get() if r.class_name == "SystemSupportForm"]
    assert "subject" in linha.request_body
    assert "impressora" not in linha.request_body and "imprime" not in linha.request_body


# --- revisão de 2026-12-23, telas finais -------------------------------------------------------------------


@pytest.fixture
def com_suporte(pessoa: Navegador) -> Navegador:
    preferir(mail_support="suporte@exemplo.com.br", mail_from="sistema@exemplo.com.br")
    return pessoa


def pedir(nav: Navegador, **dados: Any) -> dict[str, Any]:
    return nav("SystemSupportForm", "on_send", **{**CHAMADO, **dados}, static="1")


def test_1_sexto_chamado_da_hora_e_recusado_e_nao_grava(com_suporte: Navegador) -> None:
    for _ in range(5):
        assert not erros(pedir(com_suporte))
    envio = _enviar(com_suporte)
    recusa = pedir(com_suporte, attachments=[envio])
    assert erros(recusa) and "5 chamados por hora" in textos(recusa) and len(caixa_de_saida()) == 5
    criar("caio")
    com_suporte("LoginForm", "on_logout", static="1")
    com_suporte.entrar("caio", SENHA)
    com_suporte.casca()
    assert not erros(pedir(com_suporte))  # cada pessoa tem o seu limite
    with TTransaction.open("communication") as conn:  # uma hora depois
        antes = (agora() - timedelta(minutes=61)).strftime("%Y-%m-%d %H:%M:%S")
        conn.prepare("UPDATE system_mail_outbox SET created_at = ?").execute([antes])
    com_suporte("LoginForm", "on_logout", static="1")
    com_suporte.entrar("bia", SENHA)
    com_suporte.casca()
    assert not erros(pedir(com_suporte))


def test_1_o_limite_vale_para_quem_administra_e_zero_desliga(
    admin: Navegador, config_do_app: dict[str, Any]
) -> None:
    preferir(mail_support="suporte@exemplo.com.br", mail_from="sistema@exemplo.com.br")
    config_do_app["communication"]["max_tickets_per_hour"] = 1
    assert not erros(pedir(admin)) and erros(pedir(admin))
    config_do_app["communication"]["max_tickets_per_hour"] = 0
    assert not erros(pedir(admin))


def test_1_chamados_no_mesmo_instante_tambem_param_no_limite(com_suporte: Navegador) -> None:
    with ThreadPoolExecutor(8) as juntos:
        list(juntos.map(lambda _: pedir(com_suporte), range(16)))
    assert len(caixa_de_saida()) == 5


def test_1_outro_email_do_sistema_nao_conta(com_suporte: Navegador) -> None:
    for _ in range(6):
        MailService.send("bia@exemplo.com.br", "Aviso", "Oi")
    assert not erros(pedir(com_suporte))


def test_1_anexo_que_nao_cabe_na_cota_e_recusado(
    com_suporte: Navegador, config_do_app: dict[str, Any]
) -> None:
    config_do_app["communication"]["user_quota_mb"] = 1
    grande = [_enviar(com_suporte, b"x" * 600_000) for _ in range(2)]
    recusa = pedir(com_suporte, attachments=grande)
    assert erros(recusa) and "1 MB" in textos(recusa) and not caixa_de_saida()
    assert not erros(pedir(com_suporte, attachments=grande[:1]))  # o envio recusado continua valendo


def test_1_texto_longo_demais_e_recusado(com_suporte: Navegador) -> None:
    recusa = pedir(com_suporte, message=f"<p>{'á' * 26_000}</p>")  # em bytes
    assert erros(recusa) and "50 KB" in textos(recusa) and not caixa_de_saida()


def test_2_opcao_desligada_fecha_a_tela_e_o_envio(
    com_suporte: Navegador, config_do_app: dict[str, Any]
) -> None:
    assert not erros(com_suporte("SystemSupportForm")) and com_suporte.status == 200
    config_do_app["template"]["navbar"]["has_support_form"] = "0"
    com_suporte("SystemSupportForm")
    assert com_suporte.status == 403
    pedir(com_suporte)
    assert com_suporte.status == 403 and not caixa_de_saida()


def test_3_uvicorn_nao_acredita_no_endereco_que_o_pedido_diz() -> None:
    raiz = Path(__file__).resolve().parents[1]
    for arquivo in ("rodar-template.ps1", "README.md"):
        texto = (raiz / arquivo).read_text("utf-8-sig")
        comandos_ = re.findall(r"-m uvicorn .*", texto)
        assert comandos_ and all("--no-proxy-headers" in comando for comando in comandos_), arquivo


@pytest.mark.parametrize(
    ("classe", "metodo"),
    [
        ("SearchBox", "get_programs"),
        ("SystemSupportForm", "get_support_mail"),
        ("SystemSupportForm", "is_available"),
    ],
)
def test_obs_funcao_de_apoio_chamada_direto_da_403(com_suporte: Navegador, classe: str, metodo: str) -> None:
    envelope = com_suporte(classe, metodo)
    assert com_suporte.status == 403 and "suporte@" not in json.dumps(envelope)
