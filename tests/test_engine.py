"""Rotas HTTP, com a aplicação de exemplo e páginas só destes testes."""

from __future__ import annotations

import json
import re
import socket
import threading
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import uvicorn
from fastapi.testclient import TestClient

from exemplos.vitrine.casca import casca
from exemplos.vitrine.dados import preparar
from nucleo.control import TPage
from nucleo.core import AdiantiApplicationConfig, AdiantiApplicationLoader
from nucleo.core.arquivos import assinar_envio, consumir_envio, novo_arquivo_de_saida
from nucleo.core.contexto import devolver_dados, requisicao_atual
from nucleo.engine import criar_app
from nucleo.registry import MemorySessionHandler, TSession
from nucleo.widget.form import TFile

EXEMPLO = Path(__file__).resolve().parents[1] / "exemplos" / "vitrine"
H = {"X-Requested-With": "nucleo"}


class ApoioPage(TPage):
    def on_entrar(self, param: Any) -> None:
        TSession.regenerate()
        TSession.set_value("logged", True)
        TSession.set_value("login", param["login"])
        TSession.set_value("programs", {"SecretaPage": True})

    def on_somar(self, param: Any) -> None:
        antes = TSession.get_value("n") or 0
        espera.wait(0.02)
        TSession.set_value("n", antes + 1)

    def on_quebrar(self, param: Any) -> None:
        raise RuntimeError("senha do banco 123")

    @staticmethod
    def on_param(param: Any) -> None:
        devolver_dados(dict(param))

    @staticmethod
    def on_assinar(param: Any) -> None:
        devolver_dados(assinar_envio("foto", ["png"]))

    def on_campo(self, param: Any) -> None:
        campo = TFile("foto")
        campo.set_allowed_extensions(["png"])
        self.add(campo)

    @staticmethod
    def on_usar(param: Any) -> None:
        devolver_dados(consumir_envio(param["upload_id"], "foto")[1])

    @staticmethod
    def on_baixar(param: Any) -> None:
        destino = novo_arquivo_de_saida("csv")
        destino.write_text("a,b")
        TPage.open_file(destino, "relatório.csv")


class SecretaPage(TPage):
    pass


espera = threading.Event()


@pytest.fixture
def cliente(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    AdiantiApplicationLoader.set_root(EXEMPLO, "exemplos.vitrine")
    for classe in (ApoioPage, SecretaPage):
        monkeypatch.setitem(AdiantiApplicationLoader._carregadas, classe.__name__, classe)
    config = {
        "general": {"application": "teste", "seed": "s" * 32},
        "permission": {"public_classes": ["AssinanteList", "AssinanteForm", "ApoioPage"]},
        "files": {
            "output_dir": str(tmp_path / "out"),
            "upload_dir": str(tmp_path / "up"),
            "max_upload_mb": 1,
        },
    }
    AdiantiApplicationConfig.load(config)
    preparar(str(tmp_path / "exemplo.db"))
    yield TestClient(criar_app(casca, MemorySessionHandler()), base_url="https://testserver")
    AdiantiApplicationLoader.set_root("app")


def pedir(cliente: TestClient, query: str, corpo: Any = None, **extra: Any) -> Any:
    """Como o React: devolve em X-CSRF-Token o código da última resposta."""
    codigo = getattr(cliente, "csrf", None)
    cabecalhos = {**H, **({"X-CSRF-Token": codigo} if codigo else {})}
    resposta = cliente.post(f"/engine?{query}", json=corpo or {}, headers=cabecalhos, **extra)
    cliente.csrf = resposta.json().get("csrf_token", codigo)  # type: ignore[attr-defined]
    return resposta


def test_lista_e_cabecalhos(cliente: TestClient) -> None:
    resposta = pedir(cliente, "class=AssinanteList")
    envelope = resposta.json()
    assert resposta.status_code == 200
    assert set(envelope) == {"version", "request_id", "page", "commands", "errors"}
    assert resposta.headers["cache-control"] == "no-store"
    assert resposta.headers["x-content-type-options"] == "nosniff"
    assert "set-cookie" not in resposta.headers, "só ler não cria sessão"


def test_cookie_da_sessao(cliente: TestClient) -> None:
    cookie = pedir(cliente, "class=ApoioPage&method=on_somar").headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie and "secure" in cookie


def test_id_de_sessao_escolhido_por_fora_e_trocado(cliente: TestClient) -> None:
    cliente.cookies.set("nucleo_sessao", "a" * 43)
    resposta = pedir(cliente, "class=ApoioPage&method=on_somar")
    assert re.search(r"nucleo_sessao=(?!aaaa)", resposta.headers["set-cookie"])


def test_login_troca_o_id_e_libera_so_o_programa(cliente: TestClient) -> None:
    assert pedir(cliente, "class=SecretaPage").status_code == 401
    pedir(cliente, "class=ApoioPage&method=on_somar")
    antes = cliente.cookies["nucleo_sessao"]
    pedir(cliente, "class=ApoioPage&method=on_entrar", {"params": {"login": "ana"}})
    assert cliente.cookies["nucleo_sessao"] != antes
    assert pedir(cliente, "class=SecretaPage").status_code == 200
    assert pedir(cliente, "class=OutraQualquer").status_code == 403


def test_sem_cabecalho_e_recusado(cliente: TestClient) -> None:
    assert cliente.post("/engine?class=AssinanteList", json={}).status_code == 403
    assert cliente.post("/engine/upload?class=ApoioPage", files={"file": b"x"}).status_code == 403


@pytest.mark.parametrize(
    "corpo", ["{", "[]", '"x"', '{"params": [1]}', '{"form": 3}', '{"form": {"data": [1]}}', "[" * 9999]
)
def test_corpo_invalido(cliente: TestClient, corpo: str) -> None:
    resposta = cliente.post("/engine?class=AssinanteList", content=corpo, headers=H)
    assert resposta.status_code == 400 and resposta.json()["commands"][0]["kind"] == "error"


def test_corpo_grande_e_sem_tamanho(cliente: TestClient) -> None:
    grande = cliente.post("/engine?class=AssinanteList", content=b" " * (2 * 1024 * 1024 + 1), headers=H)
    assert grande.status_code == 413
    pedacos = cliente.post("/engine?class=AssinanteList", content=iter([b"{}"]), headers=H)
    assert pedacos.status_code == 411


def test_classe_e_metodo_so_da_query(cliente: TestClient) -> None:
    corpo = {
        "params": {"class": "X", "a": 1},
        "form": {"name": "f", "data": {"method": "y", "static": "0", "a": 2}},
    }
    dados = pedir(cliente, "class=ApoioPage&method=on_param&static=1", corpo).json()["data"]
    assert dados == {"class": "ApoioPage", "method": "on_param", "static": "1", "a": 2}


def test_get_e_link_so_leem(cliente: TestClient) -> None:
    assert cliente.get("/engine?class=AssinanteList&method=on_reload").status_code == 200
    for query in ("class=AssinanteList&method=delete&key=327", "class=AssinanteForm&method=on_save&nome=x"):
        assert cliente.get(f"/engine?{query}").status_code == 403
        assert pedir(cliente, query, {"from_url": True}).status_code == 403
    edicao = pedir(cliente, "class=AssinanteForm&method=on_edit", {"params": {"key": 327}, "from_url": True})
    assert edicao.json()["page"]["title"] == "Editar"


def test_erro_interno_nao_vaza(cliente: TestClient) -> None:
    resposta = pedir(cliente, "class=ApoioPage&method=on_quebrar")
    assert resposta.status_code == 500 and "senha" not in resposta.text


def test_rotas_que_nao_existem(cliente: TestClient) -> None:
    for rota in ("/docs", "/openapi.json", "/redoc", "/x"):
        assert cliente.get(rota).status_code == 404


def test_casca_mostra_so_o_permitido(cliente: TestClient) -> None:
    assert cliente.get("/engine/shell").json()["menu"][0]["items"][0]["action"] == {"class": "AssinanteList"}
    AdiantiApplicationConfig.load({"general": {"application": "teste"}})
    fechada = cliente.get("/engine/shell")
    assert fechada.status_code == 200
    assert fechada.json()["menu"] == [] and fechada.json()["home"] == {"class": "LoginForm"}


def test_menu_filtrado_em_qualquer_nivel(cliente: TestClient) -> None:
    from nucleo.core.contexto import escopo_requisicao
    from nucleo.engine.app import _so_o_permitido

    pode, nega = {"class": "AssinanteList"}, {"class": "OutraPage"}
    permitido = {"label": "y", "action": pode}
    menu = [
        {"label": "Direto", "action": pode},
        {"label": "Negado", "action": nega},
        {"label": "Site", "url": "https://exemplo.com.br"},
        {"label": "Vazio", "items": [{"label": "x", "items": [{"label": "y", "action": nega}]}]},
        {"label": "Fundo", "items": [{"label": "x", "items": [permitido, {"label": "z"}]}]},
    ]
    with escopo_requisicao():
        casca = _so_o_permitido({"menu": menu, "home": nega})
        assert [item["label"] for item in casca["menu"]] == ["Direto", "Site", "Fundo"]
        assert casca["menu"][2]["items"] == [{"label": "x", "items": [{"label": "y", "action": pode}]}]
        assert casca["home"] == pode
        assert _so_o_permitido({"menu": menu[4:], "home": nega})["home"] == pode


def test_ip_de_quem_pediu(cliente: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from nucleo.engine import app as engine

    vistos = []
    original = engine._so_o_permitido
    monkeypatch.setattr(
        engine, "_so_o_permitido", lambda casca: vistos.append(requisicao_atual().ip) or original(casca)
    )
    cliente.get("/engine/shell", headers={"X-Forwarded-For": "6.6.6.6"})
    assert vistos == ["testclient"], "o cabeçalho inventado não vale"


def _enviar(cliente: TestClient, assinado: str, nome: str = "foto.png", campo: str = "foto") -> Any:
    return cliente.post(
        "/engine/upload?class=ApoioPage",
        files={"file": (nome, b"abc")},
        data={"name": campo, "params": f'{{"signed": "{assinado}"}}'},
        headers=H,
    )


def test_envio_de_arquivo(cliente: TestClient) -> None:
    pedir(cliente, "class=ApoioPage&method=on_somar")  # cria a sessão
    assinado = pedir(cliente, "class=ApoioPage&method=on_assinar&static=1").json()["data"]
    dados = _enviar(cliente, assinado).json()["data"]
    assert dados["file_name"] == "foto.png"
    usar = {"params": {"upload_id": dados["upload_id"]}}
    assert pedir(cliente, "class=ApoioPage&method=on_usar&static=1", usar).json()["data"] == "foto.png"
    assert (
        pedir(cliente, "class=ApoioPage&method=on_usar&static=1", usar).json()["commands"][0]["kind"]
        == "error"
    )
    assert _enviar(cliente, "falso").status_code == 403
    assert _enviar(cliente, assinado, campo="outro").status_code == 403
    assert _enviar(cliente, assinado, "x.pdf").json()["commands"][0]["kind"] == "error"
    grande = cliente.post(
        "/engine/upload?class=ApoioPage",
        files={"file": ("a.png", b"x" * 1_200_000)},
        data={"name": "foto"},
        headers=H,
    )
    assert grande.status_code == 413
    sem_arquivo = cliente.post("/engine/upload?class=ApoioPage", data={"name": "foto"}, headers=H)
    assert sem_arquivo.status_code == 400
    negada = cliente.post("/engine/upload?class=X", files={"file": b"a"}, data={"name": "foto"}, headers=H)
    assert negada.status_code == 401


def test_envio_com_o_que_o_campo_manda_para_o_navegador(cliente: TestClient) -> None:
    pagina = json.dumps(pedir(cliente, "class=ApoioPage&method=on_campo").json()["page"])
    achado = re.search(r'"service": (\{"class": "\w*", "params": \{"signed": "[^"]+"\}\})', pagina)
    assert achado is not None
    servico = json.loads(achado[1])
    resposta = cliente.post(
        f"/engine/upload?class={servico['class']}",
        files={"file": ("foto.png", b"abc")},
        data={"name": "foto", "params": json.dumps(servico["params"])},
        headers=H,
    )
    assert resposta.status_code == 200 and resposta.json()["data"]["file_name"] == "foto.png"


def test_download(cliente: TestClient) -> None:
    [comando] = pedir(cliente, "class=ApoioPage&method=on_baixar&static=1").json()["commands"]
    resposta = cliente.get(comando["url"])
    assert resposta.content == b"a,b"
    assert resposta.headers["content-disposition"].startswith("attachment")
    assert resposta.headers["content-type"] == "application/octet-stream"
    assert cliente.get("/engine/download?signed=x.y").status_code == 403


def test_pedidos_juntos_da_mesma_sessao_nao_perdem_escrita(cliente: TestClient) -> None:
    pedir(cliente, "class=ApoioPage&method=on_somar")
    cookie = cliente.cookies["nucleo_sessao"]
    falhas: list[int] = []

    def somar() -> None:
        with TestClient(
            cliente.app, base_url="https://testserver", cookies={"nucleo_sessao": cookie}
        ) as outro:
            falhas.append(pedir(outro, "class=ApoioPage&method=on_somar").status_code)

    linhas = [threading.Thread(target=somar) for _ in range(8)]
    for linha in linhas:
        linha.start()
    for linha in linhas:
        linha.join()
    assert falhas == [200] * 8
    app: Any = cliente.app
    guarda = next(c.cell_contents for c in _celulas(app) if isinstance(c.cell_contents, MemorySessionHandler))
    assert guarda.read(cookie)["teste"]["n"] == 9


def _celulas(app: Any) -> list[Any]:
    rota = next(r for r in app.routes if getattr(r, "path", "") == "/engine")
    executar = next(
        c.cell_contents
        for c in rota.endpoint.__closure__
        if callable(c.cell_contents) and c.cell_contents.__name__ == "executar"
    )
    return list(executar.__closure__)


def test_exemplo_de_ponta_a_ponta(cliente: TestClient) -> None:
    novo = {
        "id": "",
        "nome": "Zé",
        "email": "ze@x.com",
        "plano": "completo",
        "pagamento": "pix",
        "cadastro": "01/01/2000",
    }
    resposta = pedir(
        cliente, "class=AssinanteForm&method=on_save", {"form": {"name": "form_assinante", "data": novo}}
    ).json()
    assert [c["command"] for c in resposta["commands"]] == ["toast", "send_data", "load_page"]
    texto = pedir(cliente, "class=AssinanteForm&method=on_edit", {"params": {"key": 604}}).text
    assert "Zé" in texto and "01/01/2000" not in texto, "campo só de leitura não é gravado"
    resposta = pedir(
        cliente, "class=AssinanteForm&method=on_save", {"form": {"name": "f", "data": {}}}
    ).json()
    assert resposta["page"] is None and resposta["commands"] == [], "erro de campo não mexe no título da tela"
    assert set(resposta["errors"]["fields"]) == {"nome", "email", "plano", "pagamento"}
    ruim = {**novo, "plano": "gratis"}
    resposta = pedir(
        cliente, "class=AssinanteForm&method=on_save", {"form": {"name": "f", "data": ruim}}
    ).json()
    assert "inválidos" in resposta["commands"][0]["text"]


# --- achados da revisão de segurança (docs/revisao/2026-12-22-seguranca-f2.md) ------------------------


def test_corpo_maior_que_o_declarado_para_no_limite(cliente: TestClient) -> None:
    """Conta os bytes que chegam, sem confiar no Content-Length."""
    declarado = {**H, "Content-Length": "10"}
    grande = b" " * (2 * 1024 * 1024 + 1)
    assert cliente.post("/engine?class=ApoioPage", content=grande, headers=declarado).status_code == 413
    limite = b'--x\r\nContent-Disposition: form-data; name="file"; filename="a.png"\r\n\r\n'
    multipart = {**declarado, "Content-Type": "multipart/form-data; boundary=x"}
    corpo = limite + b"x" * 1_200_000 + b"\r\n--x--\r\n"
    assert cliente.post("/engine/upload?class=ApoioPage", content=corpo, headers=multipart).status_code == 413


def test_tamanho_declarado_junto_com_pedacos_e_recusado(cliente: TestClient) -> None:
    """No servidor de verdade: com os dois cabeçalhos o h11 ignora o Content-Length."""
    app: Any = cliente.app
    servidor = uvicorn.Server(uvicorn.Config(app, port=0, log_level="error", lifespan="off"))
    linha = threading.Thread(target=servidor.run)
    linha.start()
    try:
        prazo = time.monotonic() + 10
        while not servidor.started and time.monotonic() < prazo:
            time.sleep(0.01)
        porta = servidor.servers[0].sockets[0].getsockname()[1]
        for rota in ("/engine?class=ApoioPage", "/engine/upload?class=ApoioPage"):
            with socket.create_connection(("127.0.0.1", porta), timeout=10) as conexao:
                conexao.sendall(
                    f"POST {rota} HTTP/1.1\r\nHost: x\r\nX-Requested-With: nucleo\r\n"
                    "Content-Length: 10\r\nTransfer-Encoding: chunked\r\n\r\n"
                    "2\r\n{}\r\n0\r\n\r\n".encode()
                )
                assert b" 400 " in conexao.recv(100).split(b"\r\n")[0], rota
    finally:
        servidor.should_exit = True
        linha.join(10)
