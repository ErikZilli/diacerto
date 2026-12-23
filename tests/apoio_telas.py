"""O template inteiro por trás da rede: servidor, casca, sessão e os três bancos com os dados iniciais."""

from __future__ import annotations

import tomllib
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.database import dados_iniciais
from app.lib.casca import casca
from app.lib.util.senha import gerar_hash
from app.service.auth.ApplicationAuthenticationService import ApplicationAuthenticationService
from nucleo.core import AdiantiApplicationConfig, AdiantiCoreApplication
from nucleo.database import TTransaction
from nucleo.engine import criar_app
from nucleo.registry import MemorySessionHandler
from tests.apoio_app import APP


class Navegador:
    """Um navegador: guarda o cookie, a página aberta e o código contra CSRF."""

    def __init__(self, cliente: TestClient, senha: str) -> None:
        self.cliente, self.senha, self.csrf, self.status = cliente, senha, "", 0

    def __call__(
        self, classe: str, metodo: str = "", from_url: bool = False, **params: Any
    ) -> dict[str, Any]:
        resposta = self.cliente.post(
            f"/engine?class={classe}&method={metodo}&static={params.pop('static', '')}",
            json={"params": params, "from_url": from_url},
            headers={"X-Requested-With": "nucleo", "X-CSRF-Token": self.csrf},
        )
        self.status = resposta.status_code
        envelope: dict[str, Any] = resposta.json()
        self.csrf = envelope.get("csrf_token", self.csrf)
        return envelope

    def casca(self) -> dict[str, Any]:
        dados: dict[str, Any] = self.cliente.get("/engine/shell").json()
        self.csrf = dados.get("csrf_token", self.csrf)
        return dados

    def entrar(self, login: str = "admin", senha: str = "", unidade: int = 1) -> dict[str, Any]:
        envelope = self("LoginForm", "on_login", login=login, password=senha or self.senha, static="1")
        if janelas(envelope):
            envelope = self("LoginForm", "on_choose_unit", unit_id=unidade, static="1")
        return envelope


@pytest.fixture
def config_do_app(bancos: dict[str, Any], tmp_path: Path) -> dict[str, Any]:
    """A configuração de verdade. Mudar aqui vale para o teste."""
    config = tomllib.loads((APP / "config" / "application.toml").read_text("utf-8"))
    config["general"]["seed"] = "s" * 32
    config["files"] = {"output_dir": str(tmp_path / "out"), "upload_dir": str(tmp_path / "up")}
    AdiantiApplicationConfig.load(config)
    return config


@pytest.fixture
def navegador(config_do_app: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> Iterator[Navegador]:
    """Só o admin, com senha forte: quem o teste criar é a pessoa 2. As contas como nascem estão em
    test_app_senha_padrao."""
    senha = "Certa#12345"
    monkeypatch.setattr(dados_iniciais, "CONTAS", dados_iniciais.CONTAS[:1])
    with TTransaction.open("permission") as conn:
        assert dados_iniciais.semear()
        conn.prepare("UPDATE system_users SET password = ?").execute([gerar_hash(senha)])
    AdiantiCoreApplication.set_action_verification(ApplicationAuthenticationService.check_action)
    app = criar_app(casca, MemorySessionHandler())
    yield Navegador(TestClient(app, base_url="https://testserver"), senha)
    AdiantiCoreApplication.set_action_verification(None)


def comandos(envelope: dict[str, Any], nome: str) -> list[dict[str, Any]]:
    return [c for c in envelope["commands"] if c["command"] == nome]


def janelas(envelope: dict[str, Any]) -> list[dict[str, Any]]:
    return [c["page"] for c in comandos(envelope, "open_window")]


def destino(envelope: dict[str, Any]) -> dict[str, Any]:
    """A ação do último load_page."""
    acao: dict[str, Any] = comandos(envelope, "load_page")[-1]["action"]
    return acao


def textos(envelope: dict[str, Any]) -> str:
    return " ".join(str(c["text"]) for c in envelope["commands"] if c.get("text"))


def erros(envelope: dict[str, Any]) -> list[Any]:
    """Mensagens de erro e campos recusados."""
    campos = (envelope.get("errors") or {}).get("fields") or {}
    return [c for c in envelope["commands"] if c.get("kind") == "error"] + list(campos.items())


def nos(arvore: Any, tipo: str) -> list[dict[str, Any]]:
    """Todos os nós de um tipo, em qualquer lugar da página."""
    if isinstance(arvore, list):
        return [no for item in arvore for no in nos(item, tipo)]
    if not isinstance(arvore, dict):
        return []
    achados = [arvore] if arvore.get("type") == tipo else []
    return achados + [no for valor in arvore.values() for no in nos(valor, tipo)]
