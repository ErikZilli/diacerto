"""Telas de Comunicação, pela rede: avisos e mensagens, e o que uma pessoa não vê da outra."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from app.control.communication.messages.SystemMessageDropdown import SystemMessageDropdown
from app.control.communication.SystemNotificationDropdown import SystemNotificationDropdown
from app.lib.control.communication.pecas import quanto_tempo, so_texto
from app.model.communication.messages.SystemMessage import SystemMessage
from app.model.communication.messages.SystemMessageTag import SystemMessageTag
from app.model.communication.SystemNotification import SystemNotification
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.database import TTransaction
from nucleo.registry import TSession
from tests.apoio_app import bancos, bancos_vazios
from tests.apoio_telas import Navegador, comandos, config_do_app, destino, erros, navegador, nos, textos
from tests.test_app_telas_admin import SENHA, criar, linhas


def abrir_como(navegador: Navegador, login: str) -> Navegador:
    navegador("LoginForm", "on_logout", static="1")
    navegador.entrar(login, SENHA)
    navegador.casca()
    return navegador


@pytest.fixture
def ana(navegador: Navegador) -> Navegador:
    """Ana é o usuário 2 e Bia o 3. Os dois só têm o grupo padrão."""
    navegador.entrar()
    assert [criar("ana"), criar("bia")] == [2, 3]
    return abrir_como(navegador, "ana")


def so_pode(*classes: str) -> None:
    AdiantiCoreApplication.set_action_verification(lambda classe, metodo: classe in classes)


def texto_da(envelope: dict[str, Any]) -> str:
    return json.dumps(envelope["page"], ensure_ascii=False)


def mensagem(**dados: Any) -> int:
    with TTransaction.open("communication"):
        padrao = {"system_user_id": 3, "system_user_to_id": 2, "subject": "Oi", "message": "<p>Texto</p>"}
        estado = {"checked": "N", "removed": "N", "viewed": "N", "dt_message": "2026-12-22 10:00:00"}
        return int(SystemMessage.create({**padrao, **estado, **dados}).id)


def ler(id: int) -> SystemMessage:
    with TTransaction.open("communication"):
        return SystemMessage(id)


def aviso(para: int = 2, **dados: Any) -> int:
    with TTransaction.open("communication"):
        padrao = {"system_user_to_id": para, "subject": "Prazo", "message": "Vence hoje", "checked": "N"}
        return int(SystemNotification.create({**padrao, "dt_message": "2026-12-22 10:00:00", **dados}).id)


# --- peças ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("momento", "esperado"),
    [
        ("2026-12-22 10:29:30", "agora"),
        ("2026-12-22 10:25:00", "há 5 min"),
        ("2026-12-22 08:00:00", "há 2 h"),
        ("2026-12-19 10:00:00", "há 3 d"),
        ("2026-11-01 10:00:00", "01/11/2026"),
        (None, ""),
    ],
)
def test_quanto_tempo(momento: Any, esperado: str, relogio: Any) -> None:
    assert quanto_tempo(momento) == esperado


def test_so_texto() -> None:
    assert so_texto("<p>Olá</p><script>x()</script><ul><li><b>mu</b>ndo</li></ul>") == "Olá mundo"
    assert so_texto("<p>1 &lt; 2 &amp;amp;</p>") == "1 < 2 &amp;"
    assert so_texto("a" * 20, 10) == "a" * 10 + "…"


# --- avisos --------------------------------------------------------------------------------------------


def test_avisos_do_sino(ana: Navegador, relogio: Any) -> None:
    for numero in range(7):
        aviso(subject=f"Aviso {numero}")
    aviso(subject="lido", checked="Y")
    aviso(subject="de amanhã", dt_message="2026-12-23 08:00:00")
    aviso(3, subject="da Bia")
    TSession.set_value("userid", 2)
    TSession.set_value("logged", True)
    so_pode()
    assert SystemNotificationDropdown.get_data() is None  # sem o programa, o sino nem aparece
    so_pode("SystemNotificationList", "SystemNotificationFormView")
    dados = SystemNotificationDropdown.get_data()
    assert dados is not None and dados["count"] == 7
    assert [item["label"] for item in dados["items"]] == [f"Aviso {n}" for n in (6, 5, 4, 3, 2)]
    assert dados["items"][0]["text"] == "há 30 min"


def test_abrir_o_aviso_marca_e_leva_a_tela(ana: Navegador) -> None:
    com_tela = aviso(
        action_url="class=SystemMessageFormView&method=on_view&id=9", action_label="Ver mensagem"
    )
    sem_tela = aviso()
    alheio = aviso(3)
    pagina = ana("SystemNotificationFormView", "on_view", id=com_tela)
    assert "Ver mensagem" in json.dumps(pagina, ensure_ascii=False) and not erros(pagina)
    assert destino(ana("SystemNotificationFormView", "on_execute_action", id=com_tela, static="1")) | {
        "static": False
    } == {
        "class": "SystemMessageFormView",
        "method": "on_view",
        "params": {"id": "9"},
        "static": False,
        "post": False,
    }
    resposta = ana("SystemNotificationFormView", "on_execute_action", id=sem_tela, static="1", na_lista="1")
    assert destino(resposta)["class"] == "SystemNotificationList"
    for metodo in ("on_view", "on_execute_action"):
        ana("SystemNotificationFormView", metodo, id=alheio, static="1")
        assert ana.status == 404
    with TTransaction.open("communication"):
        assert [linha.checked for linha in SystemNotification.order_by("id").load()] == ["Y", "Y", "N"]


def test_lista_de_avisos(ana: Navegador) -> None:
    aviso(subject="Com nome", action_url="class=WelcomeView", action_label="Ver fatura", icon="far fa-bell")
    aviso(subject="Com tela", action_url="class=WelcomeView")
    aviso(subject="Sem tela", message="<b>não é marcação</b>")
    aviso(subject="Lido", checked="Y")
    aviso(3, subject="da Bia")
    pagina = ana("SystemNotificationList", "on_reload")
    [cartoes] = nos(pagina["page"], "TCardView")
    assert pagina["page"]["container"] == "adianti_right_panel" and "da Bia" not in texto_da(pagina)
    itens = cartoes["props"]["items"]  # do mais novo para o mais antigo
    assert [bool(item["actions"][0]) for item in itens] == [False, True, True, True]
    assert [item["action_labels"][0] for item in itens[1:]] == [
        {"label": "Marcar como lido", "icon": "fas:check"},
        {"label": "Abrir", "icon": "fas:arrow-right"},
        {"label": "Ver fatura", "icon": "far:bell"},
    ]
    assert "<b>não é marcação</b>" in texto_da(pagina)


# --- mensagens -----------------------------------------------------------------------------------------


def test_enviar_para_dois_com_anexo(ana: Navegador, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)  # os anexos ficam em files/, a partir da pasta atual
    [campo] = nos(ana("SystemMessageForm", "on_clear")["page"], "TMultiFile")
    envio = ana.cliente.post(
        f"/engine/upload?class={campo['props']['service']['class']}",
        files={"file": ("nota.txt", b"conteudo")},
        data={"name": "attachments", "params": json.dumps(campo["props"]["service"]["params"])},
        headers={"X-Requested-With": "nucleo", "X-CSRF-Token": ana.csrf},
    ).json()["data"]
    dados = {
        "system_user_to_id": ["1", "3"],
        "subject": "Reunião",
        "message": "<p>Oi</p><script>x()</script>",
        "attachments": [envio],
    }
    resposta = ana("SystemMessageForm", "on_send", static="1", **dados)
    assert not erros(resposta) and "Mensagem enviada" in textos(resposta)
    with TTransaction.open("communication"):
        um, dois = SystemMessage.order_by("id").load()
    assert (um.system_user_to_id, dois.system_user_to_id, um.system_user_id) == (1, 3, 2)
    assert um.message == "<p>Oi</p>" and um.attachments and um.attachments == dois.attachments
    abrir_como(ana, "bia")
    aberta = ana("SystemMessageFormView", "on_view", id=dois.id)
    [link] = [n for n in nos(aberta["page"], "TElement") if n.get("props", {}).get("tag") == "a"]
    assert link["children"] == ["nota.txt"]
    assert ana.cliente.get(link["props"]["attributes"]["href"]).content == b"conteudo"
    assert len(list((tmp_path / "files/system/messages").rglob("*_nota.txt"))) == 1


@pytest.mark.parametrize("falta", ["system_user_to_id", "subject", "message"])
def test_envio_exige_os_campos(ana: Navegador, falta: str) -> None:
    dados: dict[str, Any] = {"system_user_to_id": ["3"], "subject": "A", "message": "<p>B</p>", falta: ""}
    assert erros(ana("SystemMessageForm", "on_send", static="1", **dados))
    with TTransaction.open("communication"):
        assert SystemMessage.count() == 0


def test_destinatario_inventado_ou_inativo(ana: Navegador) -> None:
    with TTransaction.open("permission") as conn:
        conn.query("UPDATE system_users SET active = 'N' WHERE id = 3")
    for para in ("3", "99", "x"):
        dados = {"system_user_to_id": ["1", para], "subject": "A", "message": "B"}
        assert erros(ana("SystemMessageForm", "on_send", static="1", **dados))
    with TTransaction.open("communication"):
        assert SystemMessage.count() == 0


def assuntos(envelope: dict[str, Any]) -> list[str]:
    todas = " ".join(json.dumps(linha, ensure_ascii=False) for linha in linhas(envelope))
    return [nome for nome in ("nova", "guardada", "apagada", "minha", "alheia") if nome in todas]


def test_pastas_e_marcadores(ana: Navegador) -> None:
    nova = mensagem(subject="nova")
    mensagem(subject="guardada", checked="Y")
    mensagem(subject="apagada", removed="Y")
    mensagem(subject="minha", system_user_id=2, system_user_to_id=3, removed="Y")
    alheia = mensagem(subject="alheia", system_user_id=1, system_user_to_id=3)
    with TTransaction.open("communication"):
        for id in (nova, alheia):
            SystemMessageTag.create({"system_message_id": id, "tag": "urgente'"})
    lista = "SystemMessageList"
    assert assuntos(ana(lista)) == ["nova"]
    assert assuntos(ana(lista, "filter_sent", from_url=True)) == ["minha"]
    assert assuntos(ana(lista)) == ["minha"]  # a pasta fica guardada
    assert assuntos(ana(lista, "filter_archived")) == ["guardada"]
    assert assuntos(ana(lista, "filter_trash")) == ["apagada"]
    marcada = ana(lista, "filter_tag", tag="urgente'")
    assert assuntos(marcada) == ["nova"] and "urgente'" in texto_da(marcada)
    for tag in ("x' OR '1'='1", ""):
        assert linhas(ana(lista, "filter_tag", tag=tag)) == []
    ana(lista, "filter_inbox")
    assert assuntos(ana(lista, "on_search", subject="ov")) == ["nova"]
    for metodo in ("on_delete", "delete", "on_delete_collection", "delete_collection"):
        ana(lista, metodo, key=nova, id=nova)
        assert ana.status == 403


def test_abrir_marca_como_vista_so_para_o_destinatario(ana: Navegador) -> None:
    id = mensagem(message="<p>Oi <b>Ana</b></p><img src=x onerror=alert(1)>")
    pagina = ana("SystemMessageFormView", "on_view", from_url=True, id=id)
    assert ler(id).viewed == "N"  # aberta por um endereço, só lê
    assert "onerror" not in texto_da(pagina) and "Ana" in texto_da(pagina)
    ana("SystemMessageFormView", "on_view", id=id)
    assert ler(id).viewed == "Y"
    enviada = mensagem(system_user_id=2, system_user_to_id=3)
    pagina = ana("SystemMessageFormView", "on_view", id=enviada)
    assert ler(enviada).viewed == "N" and "Arquivar" not in texto_da(pagina)


def test_arquivar_excluir_e_voltar(ana: Navegador) -> None:
    id = mensagem()
    for metodo, estado, pasta in (
        ("on_check", ("Y", "N"), "filter_inbox"),
        ("on_uncheck", ("N", "N"), "filter_archived"),
        ("on_delete", ("N", "Y"), "filter_inbox"),
        ("on_undelete", ("N", "N"), "filter_trash"),
    ):
        ana("SystemMessageFormView", metodo, from_url=True, id=id)
        assert ana.status == 403
        assert destino(ana("SystemMessageFormView", metodo, id=id))["method"] == pasta
        assert (ler(id).checked, ler(id).removed) == estado


def test_ninguem_mexe_na_mensagem_dos_outros(ana: Navegador) -> None:
    alheia = mensagem(system_user_id=1, system_user_to_id=3, subject="segredo")
    enviada = mensagem(system_user_id=2, system_user_to_id=3)
    for estranho in ("x", "1 OR 1=1", "9" * 30, ""):
        ana("SystemMessageFormView", "on_view", id=estranho)
        assert ana.status == 404
    for classe, metodo in (
        ("SystemMessageFormView", "on_view"),
        ("SystemMessageForm", "on_reply"),
        ("SystemMessageForm", "on_forward"),
        ("SystemMessageTagForm", "on_edit"),
        ("SystemMessageTagForm", "on_save"),
    ):
        assert "segredo" not in json.dumps(ana(classe, metodo, id=alheia))
        assert ana.status == 404, (classe, metodo)
    for metodo in ("on_check", "on_delete"):  # quem enviou não arquiva nem exclui a do outro
        ana("SystemMessageFormView", metodo, id=enviada)
        assert ana.status == 404 and (ler(enviada).checked, ler(enviada).removed) == ("N", "N")


def test_responder_e_encaminhar(ana: Navegador) -> None:
    id = mensagem(subject="RE: <b>x</b>", message="<p>corpo</p>")
    resposta = ana("SystemMessageForm", "on_reply", id=id)["page"]
    valores = {
        no["props"]["name"]: no["props"].get("value")
        for no in nos(resposta, "TEntry") + nos(resposta, "THtmlEditor")
    }
    assert valores["subject"] == "RE: <b>x</b>"
    assert (
        "&lt;b&gt;x" in valores["message"]
        and "corpo" in valores["message"]
        and "De: Bia" in valores["message"]
    )
    encaminhada = ana("SystemMessageForm", "on_forward", id=id)["page"]
    assert "FWD: RE:" in json.dumps(encaminhada)


def test_marcadores(ana: Navegador) -> None:
    id = mensagem()
    resposta = ana("SystemMessageTagForm", "on_save", static="1", id=id, tags=["a", " a ", "", "b"])
    assert destino(resposta)["class"] == "SystemMessageFormView"
    with TTransaction.open("communication"):
        assert [t.tag for t in SystemMessageTag.order_by("id").load()] == ["a", "b"]
    assert '"b"' in json.dumps(ana("SystemMessageTagForm", "on_edit", id=id))


def test_mensagens_do_envelope(ana: Navegador, relogio: Any) -> None:
    mensagem(subject="Nova")
    mensagem(subject="Vista", viewed="Y")
    mensagem(subject="De quem saiu", system_user_id=99)
    TSession.set_value("userid", 2)
    TSession.set_value("logged", True)
    so_pode("SystemMessageList")
    dados = SystemMessageDropdown.get_data()
    assert dados is not None and dados["count"] == 2 and len(dados["actions"]) == 1
    assert [(i["label"], i["text"]) for i in dados["items"]] == [
        ("Usuário removido", "De quem saiu · há 30 min"),
        ("Bia", "Nova · há 30 min"),
    ]
    so_pode("SystemMessageFormView")
    assert comandos(ana("SystemMessageFormView", "on_check", id=1), "script")


# --- contatos ------------------------------------------------------------------------------------------


def test_contatos(ana: Navegador) -> None:
    with TTransaction.open("permission") as conn:
        conn.query("UPDATE system_users SET phone = '(48) 99999-0000', about = '<b>oi</b>' WHERE id = 3")
        conn.query("UPDATE system_users SET active = 'N' WHERE id = 1")
    pagina = ana("SystemContactsList", "on_reload")
    [cartoes] = nos(pagina["page"], "TCardView")
    assert [item["id"] for item in cartoes["props"]["items"]] == [2, 3] and not erros(pagina)
    texto = texto_da(pagina)
    assert (
        "https://wa.me/48999990000" in texto and "mailto:bia@exemplo.com.br" in texto and "<b>oi</b>" in texto
    )
    achados = ana("SystemContactsList", "on_search", name="BI")
    assert [i["id"] for i in nos(achados["page"], "TCardView")[0]["props"]["items"]] == [3]
    escrever = ana("SystemMessageForm", "on_load", system_user_to_id="3")
    assert "Bia" in texto_da(escrever) and not erros(escrever)
