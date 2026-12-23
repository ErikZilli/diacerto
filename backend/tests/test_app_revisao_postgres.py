"""Itens 1, 4 e 5 de docs/revisao/2026-12-23-seguranca-postgres-e-pendentes.md.

O item 2 está em test_html_seguro.py.

Ana (2) e Bia (3) são da unidade 1, e Caio (4) é da 2. O administrador (1) está nas duas.
"""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.database.migracoes import PASTA, migrar
from app.model.admin.SystemUser import SystemUser
from app.model.admin.SystemUserUnit import SystemUserUnit
from app.model.apoio import onde
from app.model.communication.cota import espaco_usado
from app.model.communication.documents.SystemDocument import SystemDocument
from app.model.communication.documents.SystemDocumentGroup import SystemDocumentGroup
from app.model.communication.documents.SystemDocumentUser import SystemDocumentUser
from app.model.communication.documents.SystemFolderGroup import SystemFolderGroup
from app.model.communication.messages.SystemMessage import SystemMessage
from app.model.communication.messages.SystemMessageText import SystemMessageText
from nucleo.database import TTransaction
from nucleo.registry import TSession
from tests.apoio_app import bancos, bancos_vazios
from tests.apoio_telas import Navegador, config_do_app, erros, navegador, nos
from tests.test_app_cota_comunicacao import mandar, quantos
from tests.test_app_telas_admin import SENHA, admin
from tests.test_app_telas_comunicacao import mensagem, texto_da
from tests.test_app_telas_documentos import LISTA, ana, documento, ler, pasta, ver
from tests.test_app_unidades_comunicacao import duas, entrar

# --- 1: excluir uma pessoa -------------------------------------------------------------------------------


def _ligar(classe: Any, **dados: Any) -> None:
    with TTransaction.open("communication"):
        classe.create(dados)


def _excluir(id: int) -> None:
    with TTransaction.open("permission"):
        SystemUser(id).delete()


def _ve(tela: Navegador, login: str, unidade: int, *ids: int) -> list[bool]:
    entrar(tela, login, unidade)
    return [not erros(tela(LISTA, "on_view", id=id)) for id in ids]


@pytest.fixture
def salarios(duas: Navegador) -> tuple[Navegador, int, int, int]:
    solto, na_pasta = documento("Salarios", dono=3), pasta("Folha", dono=3)
    dentro = documento("Janeiro", dono=3, mae=na_pasta)
    _ligar(SystemDocumentGroup, document_id=solto, system_group_id=2)
    _ligar(SystemFolderGroup, system_folder_id=na_pasta, system_group_id=2)
    assert _ve(duas, "caio", 2, solto, dentro) == [False, False]
    entrar(duas, "admin")
    assert not erros(duas("SystemUserList", "delete", id=3, key=3, static="1"))
    return duas, solto, dentro, na_pasta


def test_1_excluir_nao_abre_para_outra_unidade(salarios: tuple[Navegador, int, int, int]) -> None:
    tela, solto, dentro, _ = salarios
    assert ler(SystemDocument, solto).system_user_id == 1
    assert _ve(tela, "caio", 2, solto, dentro) == [False, False] and ver(tela, "shared") == []
    assert _ve(tela, "ana", 1, solto, dentro) == [True, True]
    assert ver(tela, "shared") == ["Folha", "Salarios"]
    with TTransaction.open("permission"):  # vale a unidade de agora de quem lê
        onde(SystemUserUnit, system_user_id=2).update({"system_unit_id": 2})
    assert _ve(tela, "ana", 2, solto, dentro) == [False, False]


def test_1_salvar_o_compartilhamento_nao_solta_a_trava(salarios: tuple[Navegador, int, int, int]) -> None:
    tela, solto, dentro, na_pasta = salarios
    entrar(tela, "admin")
    for formulario, id in (("SystemDocumentShareForm", solto), ("SystemFolderShareForm", na_pasta)):
        dados = {"group_list": ["1", "2"], "user_list": []}
        assert not erros(tela(formulario, "on_save", static="1", id=id, **dados))
    assert _ve(tela, "caio", 2, solto, dentro) == [False, False]
    assert _ve(tela, "ana", 1, solto, dentro) == [True, True]


def test_1_segunda_heranca_e_administrador_excluido(
    salarios: tuple[Navegador, int, int, int],
) -> None:
    tela, solto, dentro, _ = salarios
    aviso = documento("Aviso", dono=1)
    _ligar(SystemDocumentGroup, document_id=aviso, system_group_id=2)
    with TTransaction.open("permission"):
        SystemUser(2).add_system_user_group(onde("SystemGroup", id=1).first())
        onde(SystemUserUnit, system_user_id=1, system_unit_id=2).delete()
    _excluir(1)
    assert ler(SystemDocument, solto).system_user_id == 2
    assert _ve(tela, "caio", 2, solto, dentro, aviso) == [False, False, False]


def test_1_quem_tinha_direto_e_ja_estava_cortado_continua_cortado(duas: Navegador) -> None:
    id = documento("Contrato", dono=3)
    _ligar(SystemDocumentUser, document_id=id, system_user_id=4)
    _ligar(SystemDocumentUser, document_id=id, system_user_id=2)
    _excluir(3)
    assert _ve(duas, "caio", 2, id) == [False] and _ve(duas, "ana", 1, id) == [True]


def test_1_quem_nao_administra_exclui_e_os_documentos_vao_para_o_administrador(duas: Navegador) -> None:
    id = documento("Contrato", dono=3)
    TSession.set_value("userid", 2)
    try:
        _excluir(3)
    finally:
        TSession.set_value("userid", None)
    assert ler(SystemDocument, id).system_user_id == 1


# --- 4: o texto da mensagem ------------------------------------------------------------------------------


def test_4_o_texto_e_gravado_uma_vez(ana: Navegador) -> None:
    assert not erros(mandar(ana, ["1", "3"], texto="<p>" + "x" * 150_000 + "</p>"))
    assert quantos(SystemMessage) == 2 and quantos(SystemMessageText) == 1
    for id, login in ((2, "bia"), (1, "admin")):
        entrar(ana, login)
        assert "x" * 1000 in texto_da(ana("SystemMessageFormView", "on_view", id=id))


def test_4_texto_grande_demais_e_recusado_com_aviso(ana: Navegador) -> None:
    maximo = 200 * 1024
    assert not erros(mandar(ana, ["3"], texto="x" * maximo))
    for grande in ("x" * (maximo + 1), "é" * (maximo // 2 + 1)):  # em bytes
        assert "200 KB" in str(erros(mandar(ana, ["3"], texto=grande)))
    assert quantos(SystemMessage) == 1
    [editor] = nos(ana("SystemMessageForm", "on_clear")["page"], "THtmlEditor")
    assert editor["props"]["max_bytes"] == maximo


def test_4_a_busca_pelo_texto_continua(ana: Navegador) -> None:
    mensagem(subject="A", message="<p>Reunião 100%</p>")
    mensagem(subject="B", message="<p>outra coisa</p>")
    achadas = str(ana("SystemMessageList", "on_search", static="1", subject="", message="reuni"))
    achadas += str(ana("SystemMessageList", "on_reload"))
    assert "100%" in achadas and "outra coisa" not in achadas


def test_4_o_texto_sai_com_a_ultima_mensagem(ana: Navegador) -> None:
    assert not erros(mandar(ana, ["1", "3"]))
    for sai, textos in ((2, 1), (3, 1)):
        _excluir(sai)
        assert quantos(SystemMessageText) == textos
    with TTransaction.open("communication"):
        for restante in SystemMessage.order_by("id").load():
            restante.delete()
    assert quantos(SystemMessageText) == 0


def test_4_a_migracao_junta_as_copias_antigas(bancos_vazios: Any, tmp_path: Any) -> None:
    antes = tmp_path / "communication"
    antes.mkdir()
    for arquivo in sorted((PASTA / "communication").glob("000[1-5]_*.sql")):
        (antes / arquivo.name).write_bytes(arquivo.read_bytes())
    with TTransaction.open("communication") as conn:
        migrar("communication", tmp_path)
        for id, envio, texto in (
            (1, None, "só"),
            (2, 2, "três"),
            (3, 2, "três"),
            (4, 2, "três"),
            (6, 5, "resta"),
        ):
            sql = "INSERT INTO system_message (id, sending_id, message) VALUES (?, ?, ?)"
            conn.prepare(sql).execute([id, envio, texto])
    with TTransaction.open("communication"):
        migrar("communication")
        assert [m.message for m in SystemMessage.order_by("id").load()] == [
            "só",
            "três",
            "três",
            "três",
            "resta",
        ]
        assert SystemMessageText.count() == 3


# --- 5: envios ao mesmo tempo ----------------------------------------------------------------------------


def _outra_sessao(tela: Navegador) -> tuple[Navegador, Any]:
    """Outro navegador da Ana, com um arquivo de 700 KB enviado e ainda não gravado."""
    nova = Navegador(TestClient(tela.cliente.app, base_url="https://testserver"), "")
    nova.entrar("ana", SENHA)
    nova.casca()
    [campo] = nos(nova("SystemDriveDocumentUploadForm", "on_new")["page"], "TFile")
    servico = campo["props"]["service"]
    resposta = nova.cliente.post(
        f"/engine/upload?class={servico['class']}",
        files={"file": ("a.zip", b"x" * 700_000)},
        data={"name": "filename", "params": json.dumps(servico["params"])},
        headers={"X-Requested-With": "nucleo", "X-CSRF-Token": nova.csrf},
    )
    return nova, resposta.json()["data"]


def test_5_envios_juntos_nao_passam_da_cota(ana: Navegador, config_do_app: dict[str, Any]) -> None:
    config_do_app["communication"]["user_quota_mb"] = 1
    sessoes = [_outra_sessao(ana) for _ in range(6)]
    todos = Barrier(len(sessoes))

    def gravar(sessao: tuple[Navegador, Any]) -> bool:
        tela, envio = sessao
        todos.wait()
        return not erros(tela("SystemDriveDocumentUploadForm", "on_save", static="1", filename=envio))

    with ThreadPoolExecutor(len(sessoes)) as juntos:
        gravados = list(juntos.map(gravar, sessoes))
    assert gravados.count(True) == 1 == quantos(SystemDocument)
    with TTransaction.open("communication"):
        assert espaco_usado(2) == 700_000
