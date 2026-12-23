import json
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

import pytest

from nucleo.core.excecoes import NucleoError
from nucleo.http import AdiantiHttpClient


class Eco(BaseHTTPRequestHandler):
    def _responder(self) -> None:
        corpo = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()
        eco = {
            "metodo": self.command,
            "url": self.path,
            "corpo": corpo,
            "auth": self.headers["Authorization"],
        }
        eco["extra"] = self.headers["X-Extra"]
        respostas: dict[str, tuple[int, str]] = {
            "/texto": (200, "<html>"),
            "/status": (200, '{"status": "error", "message": "ruim"}'),
            "/erro": (400, '{"error": {"message": "sem saldo"}}'),
            "/erros": (422, '{"errors": "faltou nome"}'),
            "/lista": (200, "[1, 2]"),
        }
        codigo, texto = respostas.get(self.path, (200, json.dumps({"status": "success", "data": eco})))
        self.send_response(codigo)
        self.end_headers()
        self.wfile.write(texto.encode())

    do_GET = do_POST = do_PUT = do_DELETE = _responder

    def log_message(self, *args: Any) -> None: ...


@pytest.fixture(scope="module")
def url() -> Iterator[str]:
    servidor = HTTPServer(("127.0.0.1", 0), Eco)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{servidor.server_port}"
    servidor.shutdown()


def test_post_manda_json_e_devolve_data(url: str) -> None:
    eco = AdiantiHttpClient.request(url + "/x", "post", {"a": "ç"}, "Bearer 1", {"X-Extra": "e"})
    assert (eco["metodo"], json.loads(eco["corpo"]), eco["auth"], eco["extra"]) == (
        "POST",
        {"a": "ç"},
        "Bearer 1",
        "e",
    )


def test_get_manda_na_url(url: str) -> None:
    eco = AdiantiHttpClient.request(url + "/x", "GET", {"a": "b c"})
    assert (eco["url"], eco["corpo"]) == ("/x?a=b+c", "")


def test_lista(url: str) -> None:
    assert AdiantiHttpClient.request(url + "/lista", "GET") == [1, 2]


@pytest.mark.parametrize(
    ("caminho", "mensagem"),
    [("/status", "ruim"), ("/erro", "sem saldo"), ("/erros", "faltou nome"), ("/texto", "JSON")],
)
def test_erros(url: str, caminho: str, mensagem: str) -> None:
    with pytest.raises(NucleoError, match=mensagem):
        AdiantiHttpClient.request(url + caminho, "GET")


@pytest.mark.parametrize("ruim", ["file:///etc/passwd", "http://127.0.0.1:1/"])
def test_url_que_nao_serve(ruim: str) -> None:
    with pytest.raises(NucleoError):
        AdiantiHttpClient.request(ruim, "GET")
