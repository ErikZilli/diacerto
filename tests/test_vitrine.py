"""As páginas da vitrine abrem e as ações gravam, com o servidor do exemplo inteiro."""

from __future__ import annotations

import tomllib
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from exemplos.vitrine.casca import casca
from exemplos.vitrine.dados import preparar
from exemplos.vitrine.model.Negocio import Negocio
from exemplos.vitrine.model.Reserva import Reserva
from exemplos.vitrine.model.Venda import Venda
from nucleo.core import AdiantiApplicationConfig, AdiantiApplicationLoader
from nucleo.database import TTransaction
from nucleo.engine import criar_app
from nucleo.registry import MemorySessionHandler

EXEMPLO = Path(__file__).resolve().parents[1] / "exemplos" / "vitrine"
PAGINAS = ("Campos", "Banco", "Vendas", "Dialogos", "Kanban", "Agenda", "Pecas", "Graficos")


class Tela:
    def __init__(self, cliente: TestClient) -> None:
        self.cliente, self.csrf = cliente, ""

    def __call__(self, classe: str, metodo: str = "", **params: Any) -> dict[str, Any]:
        cabecalhos = {"X-Requested-With": "nucleo", "X-CSRF-Token": self.csrf}
        envelope: dict[str, Any] = self.cliente.post(
            f"/engine?class={classe}&method={metodo}", json={"params": params}, headers=cabecalhos
        ).json()
        self.csrf = envelope.get("csrf_token", self.csrf)
        return envelope


@pytest.fixture
def tela(tmp_path: Path) -> Iterator[Tela]:
    config = tomllib.loads((EXEMPLO / "config" / "application.toml").read_text("utf-8"))
    config["general"]["seed"] = "s" * 32
    config["files"] = {"output_dir": str(tmp_path / "out"), "upload_dir": str(tmp_path / "up")}
    AdiantiApplicationConfig.load(config)
    AdiantiApplicationLoader.set_root(EXEMPLO, "exemplos.vitrine")
    preparar(str(tmp_path / "exemplo.db"))
    yield Tela(TestClient(criar_app(casca, MemorySessionHandler()), base_url="http://testserver"))
    AdiantiApplicationLoader.set_root("app")


def _textos(envelope: dict[str, Any]) -> str:
    return " ".join(str(c.get("text", "")) for c in envelope["commands"])


def _erros(envelope: dict[str, Any]) -> list[Any]:
    return [c for c in envelope["commands"] if c.get("kind") == "error"]


@pytest.mark.parametrize("nome", PAGINAS)
def test_pagina_abre(tela: Tela, nome: str) -> None:
    envelope = tela(f"Vitrine{nome}")
    assert envelope["page"] and not _erros(envelope), envelope["commands"]


def test_menu_leva_a_todas_as_paginas(tela: Tela) -> None:
    itens = tela.cliente.get("/engine/shell").json()["menu"][1]["items"]
    assert [i["action"]["class"] for i in itens] == [f"Vitrine{nome}" for nome in PAGINAS]


def test_formulario_valida_e_devolve_o_que_recebeu(tela: Tela) -> None:
    assert "Preenchido" in _textos(tela("VitrineCampos", "on_preencher")).title()
    assert "nome" in tela("VitrineCampos", "on_save", nome="")["errors"]["fields"]
    dados = {"nome": "Marina Couto", "cpf": "529.982.247-25", "cnpj": "11.222.333/0001-81"}
    certo = tela("VitrineCampos", "on_save", **dados, itens=[{"produto": "Tapete", "preco": "10,00"}])
    assert "Marina Couto" in _textos(certo) and "Tapete" in _textos(certo)


def test_campo_do_banco_recusa_cidade_de_outro_estado(tela: Tela) -> None:
    assert "Içara" not in _textos(tela("VitrineBanco", "on_enviar", cidade_sc="1"))
    assert "cidade_sc" in tela("VitrineBanco", "on_enviar", cidade_sc="7")["errors"]["fields"]


def test_datagrid_edita_exporta_e_abre_a_venda(tela: Tela) -> None:
    assert not _erros(
        tela("VitrineVendas", "on_inline_edit", key="1", id="1", field="valor", value="1.234,56")
    )
    with TTransaction.open("exemplo"):
        assert Venda(1).valor == 1234.56
    assert _erros(tela("VitrineVendas", "on_inline_edit", key="1", id="1", field="valor", value="abc"))
    for formato in ("csv", "xls", "pdf", "xml"):
        assert not _erros(tela("VitrineVendas", f"on_export_{formato}", static="1"))
    for classe in ("VitrineJanela", "VitrineCortina"):
        assert "1.234,56" in str(tela(classe, "on_ver", key="1"))
        assert _erros(tela(classe, "on_ver", key="999"))


def test_kanban_e_agenda_gravam(tela: Tela) -> None:
    assert not _erros(tela("VitrineKanban", "on_mover", key="1", stage_id="4", order=["1"], static="1"))
    novo = {"start_time": "2027-01-04T10:00", "end_time": "2027-01-04T11:00", "static": "1"}
    assert not _erros(tela("VitrineAgenda", "on_mover", key="1", **novo))
    with TTransaction.open("exemplo"):
        assert Negocio(1).etapa_id == 4 and Reserva(1).inicio == "2027-01-04 10:00:00"
    assert _erros(tela("VitrineAgenda", "on_mover", key="1", **{**novo, "end_time": "2027-01-04T09:00"}))
    assert _erros(tela("VitrineKanban", "on_mover", key="99", stage_id="4", static="1"))
