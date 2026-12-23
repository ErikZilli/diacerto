"""Um teste por achado das revisões de segurança da F2 e da F3 que toca login e sessão."""

from __future__ import annotations

import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from nucleo.base import TStandardSeek
from nucleo.control import TPage
from nucleo.core import AdiantiApplicationConfig, AdiantiApplicationLoader
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.arquivos import assinar_envio, consumir_envio
from nucleo.core.contexto import devolver_dados
from nucleo.database import TCriteria, TFilter, TRecord, TTransaction
from nucleo.engine import app as engine
from nucleo.engine import criar_app
from nucleo.registry import MemorySessionHandler, TSession
from nucleo.service import AdiantiAutocompleteService, AdiantiMultiSearchService
from nucleo.wrapper import BootstrapFormBuilder

H = {"X-Requested-With": "nucleo"}


class Pedido(TRecord):
    TABLENAME = "pedido"
    IDPOLICY = "max"


class PedidoList(TPage):
    """Página protegida que usa as três buscas."""

    @staticmethod
    def on_assinar(param: Any) -> None:
        criterio = TCriteria()
        criterio.add(TFilter("unidade", "=", TSession.get_value("userunitid")))
        devolver_dados(
            {
                "AdiantiMultiSearchService": AdiantiMultiSearchService.assinar(
                    "teste", Pedido, "id", "nome", criteria=criterio
                ),
                "AdiantiAutocompleteService": AdiantiAutocompleteService.assinar(
                    "teste", Pedido, "nome", criteria=criterio
                ),
                "TStandardSeek": TStandardSeek.assinar_busca(
                    "teste", "Pedido", "nome", "id", "nome", "form", criteria=criterio
                ),
                "envio": assinar_envio("foto", ["png"]),
            }
        )

    @staticmethod
    def on_gravar(param: Any) -> None:
        """Não chama validate() nem get_data()."""
        devolver_dados("gravou")

    @staticmethod
    def on_usar(param: Any) -> None:
        devolver_dados(consumir_envio(param["upload_id"], "foto")[1])


class EntradaPage(TPage):
    """Pública: faz o papel do LoginForm."""

    @staticmethod
    def on_entrar(param: Any) -> None:
        TSession.regenerate()
        TSession.set_value("logged", True)
        TSession.set_value("login", "ana")
        TSession.set_value("userunitid", param.get("unidade", 1))
        programas = param.get("programas", ["PedidoList", "OutraList"])
        TSession.set_value("programs", dict.fromkeys(programas, True))

    @staticmethod
    def on_trocar_unidade(param: Any) -> None:
        TSession.set_value("userunitid", 2)

    @staticmethod
    def on_perder_acesso(param: Any) -> None:
        TSession.set_value("programs", {})

    @staticmethod
    def on_sair(param: Any) -> None:
        TSession.free_session()
        TSession.regenerate()

    @staticmethod
    def on_formulario(param: Any) -> None:
        BootstrapFormBuilder("f").enable_csrf_protection()
        devolver_dados(TSession.get_value("csrf_token_f"))


class OutraList(TPage):
    pass


def casca() -> dict[str, Any]:
    acao, negada = {"class": "PedidoList"}, {"class": "NegadaList"}
    return {
        "app": {"name": "x"},
        "home": acao,
        "menu": [{"label": "Pedidos", "action": acao}],
        "toolbar": ["Caixa: R$ 10"],
        "notifications": {"count": 3, "items": []},
        "user": {
            "name": "Ana",
            "menu": [{"label": "Pedidos", "action": acao}, {"label": "N", "action": negada}],
        },
    }


class Navegador:
    """Um navegador com a aba aberta: guarda o cookie e o código CSRF como o React."""

    def __init__(self, app: Any) -> None:
        self.http = TestClient(app, base_url="https://testserver")
        self.csrf: str | None = None

    def cabecalhos(self) -> dict[str, str]:
        return {**H, **({"X-CSRF-Token": self.csrf} if self.csrf else {})}

    def __call__(self, classe: str, metodo: str = "", **params: Any) -> Any:
        query = f"class={classe}&method={metodo}" + ("&static=1" if metodo else "")
        resposta = self.http.post(f"/engine?{query}", json={"params": params}, headers=self.cabecalhos())
        self.csrf = resposta.json().get("csrf_token", self.csrf)
        return resposta

    def enviar(self, classe: str, assinado: str) -> Any:
        dados = {"name": "foto", "params": f'{{"signed": "{assinado}"}}'}
        url = f"/engine/upload?class={classe}"
        return self.http.post(url, files={"file": ("a.png", b"x")}, data=dados, headers=self.cabecalhos())


@pytest.fixture
def aplicacao(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Any]:
    for classe in (Pedido, PedidoList, EntradaPage, OutraList):
        monkeypatch.setitem(AdiantiApplicationLoader._carregadas, classe.__name__, classe)
    AdiantiApplicationConfig.load(
        {
            "general": {"application": "teste", "seed": "s" * 32},
            "permission": {"public_classes": ["EntradaPage"]},
            "files": {"upload_dir": str(tmp_path / "up"), "max_upload_mb": 1},
        }
    )
    yield criar_app(casca, MemorySessionHandler())


@pytest.fixture
def nav(aplicacao: Any) -> Navegador:
    return Navegador(aplicacao)


@pytest.fixture
def pedidos(banco: Any) -> None:
    with TTransaction.open("teste") as conn:
        conn.query("CREATE TABLE pedido (id integer primary key, nome varchar(20), unidade integer)")
        conn.query("INSERT INTO pedido VALUES (1, 'um', 1), (2, 'dois', 2)")


# --- F2 item 12 e F3 item 2: assinatura ----------------------------------------------------------------

BUSCAS = {
    "AdiantiMultiSearchService": ("on_search", {"value": "um"}),
    "AdiantiAutocompleteService": ("on_search", {"value": "um"}),
    "TStandardSeek": ("on_setup", {}),
}


def buscar(nav: Navegador, servico: str, assinado: str) -> Any:
    metodo, extra = BUSCAS[servico]
    return nav(servico, metodo, signed=assinado, **extra)


@pytest.mark.usefixtures("pedidos")
@pytest.mark.parametrize("servico", BUSCAS)
@pytest.mark.parametrize("motivo", ["sair", "entrar de novo", "unidade", "permissão", "prazo"])
def test_assinatura_perde_o_valor(
    nav: Navegador, servico: str, motivo: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    nav("EntradaPage", "on_entrar")
    assinado = nav("PedidoList", "on_assinar").json()["data"][servico]
    antes = buscar(nav, servico, assinado)
    assert antes.status_code == 200 and all(c.get("kind") != "error" for c in antes.json()["commands"])
    if motivo == "sair":
        nav("EntradaPage", "on_sair")
    elif motivo == "entrar de novo":
        nav("EntradaPage", "on_entrar")
    elif motivo == "unidade":
        nav("EntradaPage", "on_trocar_unidade")
    elif motivo == "permissão":
        nav("EntradaPage", "on_perder_acesso")
    else:
        daqui_a_pouco = time.time() + 2 * 3600 + 1
        monkeypatch.setattr("nucleo.core.assinatura.time.time", lambda: daqui_a_pouco)
    depois = buscar(nav, servico, assinado)
    assert depois.status_code == (401 if motivo == "sair" else 403), depois.json()
    assert "data" not in depois.json() and depois.json()["page"] is None
    if motivo in ("unidade", "prazo", "entrar de novo"):
        assert "Recarregue a página" in depois.json()["commands"][0]["text"]


@pytest.mark.usefixtures("pedidos")
def test_janela_de_busca_aberta_tambem_perde_o_valor(nav: Navegador) -> None:
    """A configuração fica na sessão depois do on_setup: os pedidos seguintes conferem de novo."""
    nav("EntradaPage", "on_entrar")
    nav("TStandardSeek", "on_setup", signed=nav("PedidoList", "on_assinar").json()["data"]["TStandardSeek"])
    assert nav("TStandardSeek", "on_select", key=1).json()["commands"][0]["data"] == {"id": 1, "nome": "um"}
    nav("EntradaPage", "on_perder_acesso")
    recusado = nav("TStandardSeek", "on_select", key=1)
    assert recusado.status_code == 403 and "um" not in recusado.text


# --- F3 item 9: CSRF -----------------------------------------------------------------------------------


def test_csrf_vale_em_todo_envio_de_quem_esta_logado(nav: Navegador) -> None:
    nav("EntradaPage", "on_entrar")
    certo = nav.csrf
    assert certo and nav("PedidoList", "on_gravar").json()["data"] == "gravou"
    for errado in (None, "x"):
        nav.csrf = errado
        recusado = nav("PedidoList", "on_gravar")
        assert recusado.status_code == 403 and "data" not in recusado.json()
        assert "csrf_token" not in recusado.json(), "a recusa não entrega o código"
        assert nav.enviar("PedidoList", "x").status_code == 403
    nav.csrf = certo
    assert nav("PedidoList", "on_gravar").status_code == 200


def test_csrf_muda_no_login_e_a_casca_entrega_o_novo(nav: Navegador) -> None:
    assert "csrf_token" not in nav.http.get("/engine/shell").json()
    assert "csrf_token" not in nav("EntradaPage", "on_sair").json()  # visitante não tem
    nav("EntradaPage", "on_entrar")
    primeiro, do_formulario = nav.csrf, nav("EntradaPage", "on_formulario").json()["data"]
    nav("EntradaPage", "on_entrar")
    assert nav.csrf and nav.csrf != primeiro
    assert nav("EntradaPage", "on_formulario").json()["data"] != do_formulario
    novo, nav.csrf = nav.csrf, primeiro  # aba que ficou aberta desde antes
    velha = nav("PedidoList", "on_gravar")
    assert velha.status_code == 403 and "Recarregue a página" in velha.json()["commands"][0]["text"]
    assert nav.http.get("/engine/shell").json()["csrf_token"] == novo


# --- F2 item 14: casca ---------------------------------------------------------------------------------


def test_casca_sem_login_nao_leva_dados_de_ninguem(aplicacao: Any, nav: Navegador) -> None:
    aberta = nav.http.get("/engine/shell").json()
    assert not {"user", "notifications", "toolbar"} & set(aberta)
    assert "Ana" not in str(aberta)
    nav("EntradaPage", "on_entrar")
    logada = nav.http.get("/engine/shell").json()
    assert logada["notifications"]["count"] == 3 and logada["toolbar"] == ["Caixa: R$ 10"]
    assert [item["label"] for item in logada["user"]["menu"]] == ["Pedidos"]
    demonstracao = criar_app(lambda: {**casca(), "public": ["user"]})
    publica = Navegador(demonstracao).http.get("/engine/shell").json()
    assert publica["user"] == {"name": "Ana", "menu": []}
    assert not {"public", "toolbar"} & set(publica)


# --- F2 item 15: envio ---------------------------------------------------------------------------------


def test_envio_sem_permissao_nem_le_o_arquivo(nav: Navegador, monkeypatch: pytest.MonkeyPatch) -> None:
    lidos: list[int] = []

    def formulario(*_: Any, **__: Any) -> Any:
        lidos.append(1)
        raise AssertionError("não podia ler o corpo")

    monkeypatch.setattr(engine.Request, "form", formulario)
    assert nav.enviar("PedidoList", "x").status_code == 401
    nav("EntradaPage", "on_entrar", programas=[])
    assert nav.enviar("PedidoList", "x").status_code == 403
    assert lidos == []


def test_envio_assinado_para_outra_pagina_e_recusado(nav: Navegador) -> None:
    nav("EntradaPage", "on_entrar")
    assinado = nav("PedidoList", "on_assinar").json()["data"]["envio"]
    assert nav.enviar("OutraList", assinado).status_code == 403
    assert nav.enviar("PedidoList", assinado).json()["data"]["file_name"] == "a.png"


def test_envios_pendentes_tem_limite(nav: Navegador, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("nucleo.core.arquivos._MAXIMO_PENDENTE", 2)
    nav("EntradaPage", "on_entrar")
    assinado = nav("PedidoList", "on_assinar").json()["data"]["envio"]
    [primeiro, _] = [nav.enviar("PedidoList", assinado).json()["data"]["upload_id"] for _ in range(2)]
    assert nav.enviar("PedidoList", assinado).json()["commands"][0]["kind"] == "error"
    assert nav("PedidoList", "on_usar", upload_id=primeiro).json()["data"] == "a.png"
    assert "data" in nav.enviar("PedidoList", assinado).json()  # salvar libera a vaga


# --- F2 item 17: endereço ------------------------------------------------------------------------------


def test_endereco_vem_da_configuracao_e_host_falso_e_recusado(aplicacao: Any) -> None:
    from nucleo.core.contexto import escopo_requisicao

    config = AdiantiApplicationConfig.get()
    with escopo_requisicao({}, {}, "https://site-falso.com/"):
        assert AdiantiCoreApplication.get_system_url() == "https://site-falso.com"
        config["general"]["url"] = "https://app.exemplo.com.br/"
        assert AdiantiCoreApplication.get_system_url() == "https://app.exemplo.com.br"
    cliente = TestClient(criar_app(casca), base_url="https://app.exemplo.com.br")
    assert cliente.get("/engine/shell").status_code == 200
    for host in ("localhost:8000", "127.0.0.1:8000"):
        assert cliente.get("/engine/shell", headers={"Host": host}).status_code == 200
    assert cliente.get("/engine/shell", headers={"Host": "site-falso.com"}).status_code == 400
