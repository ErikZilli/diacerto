"""Achado 4 de docs/revisao/2026-12-22-seguranca-comunicacao.md: perder o acesso derruba o link na hora."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest

from app.model.admin.SystemUserUnit import SystemUserUnit
from app.model.apoio import onde
from app.model.communication.documents.SystemDocument import SystemDocument
from app.model.communication.documents.SystemDocumentUser import SystemDocumentUser
from app.model.communication.documents.SystemFolder import SystemFolder
from nucleo.database import TTransaction
from tests.apoio_app import bancos, bancos_vazios
from tests.apoio_telas import Navegador, config_do_app, navegador, nos
from tests.test_app_telas_admin import admin
from tests.test_app_telas_comunicacao import abrir_como
from tests.test_app_telas_documentos import LISTA, ana, enviar, pasta


def _parar() -> None:
    onde(SystemDocumentUser, document_id=1).delete()


def _lixeira() -> None:
    onde(SystemDocument, id=1).update({"in_trash": "Y"})


def _pasta_na_lixeira() -> None:
    onde(SystemFolder, id=1).update({"in_trash": "Y"})


def _dona_muda_de_unidade() -> None:
    with TTransaction.open("permission"):
        onde(SystemUserUnit, system_user_id=2).update({"system_unit_id": 2})


@pytest.mark.parametrize("perder", [_parar, _lixeira, _pasta_na_lixeira, _dona_muda_de_unidade])
def test_o_link_cai_na_hora(ana: Navegador, perder: Callable[[], None]) -> None:
    enviar(ana, "a.png", b"imagem", system_folder_id=pasta("P", dono=2))
    with TTransaction.open("communication"):
        SystemDocumentUser.create({"document_id": 1, "system_user_id": 3})
    da_dona = _endereco(ana)
    assert ana.cliente.get(da_dona).content == b"imagem"
    abrir_como(ana, "bia")
    da_bia = _endereco(ana)
    for _ in range(2):  # o link serve mais de uma vez enquanto ela tem acesso
        assert ana.cliente.get(da_bia).content == b"imagem"
    with TTransaction.open("communication"):
        perder()
    resposta = ana.cliente.get(da_bia)
    assert resposta.status_code == 404 and b"imagem" not in resposta.content


def _endereco(tela: Navegador) -> str:
    imagens: list[Any] = [
        no for no in nos(tela(LISTA, "on_view", id=1)["page"], "TElement") if no["props"].get("tag") == "img"
    ]
    return str(imagens[0]["props"]["attributes"]["src"])
