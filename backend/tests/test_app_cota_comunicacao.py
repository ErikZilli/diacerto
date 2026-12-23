"""Achado 3 de docs/revisao/2026-12-22-seguranca-comunicacao.md: espaço por pessoa e destinatários."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from app.model.communication.cota import espaco_usado
from app.model.communication.documents.SystemDocument import SystemDocument
from app.model.communication.messages.SystemMessage import SystemMessage
from nucleo.database import TTransaction
from tests.apoio_app import bancos, bancos_vazios
from tests.apoio_telas import Navegador, config_do_app, erros, navegador, nos
from tests.test_app_telas_admin import admin
from tests.test_app_telas_comunicacao import abrir_como
from tests.test_app_telas_documentos import LISTA, ana, documento, enviar, ler

MB = 1024 * 1024


@pytest.fixture
def um_mega(ana: Navegador, config_do_app: dict[str, Any]) -> Navegador:
    config_do_app["communication"]["user_quota_mb"] = 1
    return ana


def usado(pessoa: int = 2) -> int:
    with TTransaction.open("communication"):
        return espaco_usado(pessoa)


def quantos(modelo: Any) -> int:
    with TTransaction.open("communication"):
        return int(modelo.count())


def no_disco() -> list[Path]:
    return [a for a in Path("files").rglob("*") if a.is_file() and ".registro" not in a.parts]


def mandar(tela: Navegador, para: list[str], *anexos: bytes, texto: str = "oi") -> dict[str, Any]:
    [campo] = nos(tela("SystemMessageForm", "on_clear")["page"], "TMultiFile")
    servico = campo["props"]["service"]
    enviados = [
        tela.cliente.post(
            f"/engine/upload?class={servico['class']}",
            files={"file": ("a.txt", dados)},
            data={"name": "attachments", "params": json.dumps(servico["params"])},
            headers={"X-Requested-With": "nucleo", "X-CSRF-Token": tela.csrf},
        ).json()["data"]
        for dados in anexos
    ]
    dados = {"system_user_to_id": para, "subject": "A", "message": texto, "attachments": enviados}
    return tela("SystemMessageForm", "on_send", static="1", **dados)


def test_padrao_de_fabrica(config_do_app: dict[str, Any]) -> None:
    opcoes = config_do_app["communication"]
    assert (opcoes["user_quota_mb"], opcoes["max_recipients"]) == (100, 50)


def test_envio_que_passa_da_cota_e_recusado_e_nao_sobra_no_disco(um_mega: Navegador) -> None:
    assert not erros(enviar(um_mega, "a.zip", b"x" * 600_000))
    assert usado() == 600_000
    recusa = enviar(um_mega, "b.zip", b"x" * 600_000)
    assert erros(recusa) and "1 MB" in json.dumps(recusa, ensure_ascii=False)
    assert quantos(SystemDocument) == 1 and len(no_disco()) == 1
    assert not erros(enviar(abrir_como(um_mega, "bia"), "b.zip", b"x" * 600_000))  # cada pessoa tem a sua


def test_excluir_de_vez_devolve_o_espaco_e_a_lixeira_nao(um_mega: Navegador) -> None:
    enviar(um_mega, "a.zip", b"x" * 900_000)
    um_mega(LISTA, "on_trash", type="file", id=1, static="1")
    assert usado() == 900_000
    um_mega(LISTA, "permanently_delete", type="file", id=1, static="1")
    assert usado() == 0 and not erros(enviar(um_mega, "b.zip", b"x" * 900_000))


def test_texto_escrito_na_tela_tambem_conta(um_mega: Navegador) -> None:
    novo = {"content_type": "text", "title": "T"}
    tela = "SystemDriveDocumentCreateForm"
    assert not erros(um_mega(tela, "on_save", static="1", content="é" * 300_000, **novo))
    assert usado() == 600_000  # em bytes
    assert erros(um_mega(tela, "on_save", static="1", content="é" * 300_000, **novo))
    # editar conta só a diferença: trocar por um do mesmo tamanho cabe, crescer demais não
    editor = "SystemTextDocumentEditor"
    assert not erros(um_mega(editor, "on_save", static="1", id=1, text="ã" * 300_000))
    assert erros(um_mega(editor, "on_save", static="1", id=1, text="ã" * 600_000))
    assert ler(SystemDocument, 1).content == "ã" * 300_000


def test_editar_um_arquivo_de_texto_conta_a_diferenca(um_mega: Navegador) -> None:
    enviar(um_mega, "a.txt", b"x" * 900_000)
    editor = "SystemTextDocumentEditor"
    assert erros(um_mega(editor, "on_save", static="1", id=1, text="y" * 1_100_000))
    assert usado() == 900_000
    assert not erros(um_mega(editor, "on_save", static="1", id=1, text="y" * 100))
    assert usado() == 100


def test_descricao_conta(um_mega: Navegador) -> None:
    id = documento("Plano", content="")
    grande = {"id": id, "title": "Plano", "description": "d" * 1_100_000}
    assert erros(um_mega("SystemDocumentFormWindow", "on_save", static="1", **grande))
    assert usado() == 0


def test_anexo_conta_uma_vez_para_quem_mandou(um_mega: Navegador) -> None:
    assert not erros(mandar(um_mega, ["1", "3"], b"x" * 600_000))
    assert usado() == 600_000 and usado(3) == usado(1) == 0
    antes = quantos(SystemMessage)
    assert erros(mandar(um_mega, ["3"], b"x" * 300_000, b"x" * 300_000))
    assert quantos(SystemMessage) == antes and len(no_disco()) == 1


def test_o_texto_da_mensagem_nao_conta(um_mega: Navegador) -> None:
    enviar(um_mega, "a.zip", b"x" * (MB - 10))
    assert not erros(mandar(um_mega, ["1", "3"], texto="x" * 200_000))  # espaço cheio não cala ninguém
    assert usado() == MB - 10
    assert erros(mandar(um_mega, ["3"], b"x" * 11)) and quantos(SystemMessage) == 2


def test_cota_zero_nao_limita(um_mega: Navegador, config_do_app: dict[str, Any]) -> None:
    config_do_app["communication"]["user_quota_mb"] = 0
    assert not erros(enviar(um_mega, "a.zip", b"x" * (MB + 1)))


def test_destinatario_repetido_recebe_uma_vez(ana: Navegador) -> None:
    assert not erros(mandar(ana, ["3"] * 3000))
    assert quantos(SystemMessage) == 1


def test_maximo_de_destinatarios(ana: Navegador, config_do_app: dict[str, Any]) -> None:
    config_do_app["communication"]["max_recipients"] = 1
    recusa = mandar(ana, ["1", "3"])
    assert erros(recusa) and quantos(SystemMessage) == 0
    [campo] = nos(ana("SystemMessageForm", "on_clear")["page"], "TMultiSearch")
    assert campo["props"]["max_size"] == 1
