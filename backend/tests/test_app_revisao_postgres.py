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
