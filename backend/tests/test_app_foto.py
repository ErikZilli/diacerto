"""Foto de perfil: envio, conferência, redução e quem pode ver, nos dois bancos."""

from __future__ import annotations

import io
import json
import subprocess
import sys
import threading
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.model.admin.SystemUser import SystemUser
from app.service.system.SystemPhotoService import STUB, SystemPhotoService
from nucleo.core.excecoes import NucleoError
from nucleo.database import TTransaction
from tests.apoio_app import bancos, bancos_vazios  # noqa: F401
from tests.apoio_telas import (  # noqa: F401
    Navegador,
    config_do_app,
    erros,
    navegador,
    nos,
    textos,
)
from tests.test_app_revisao_telas import entrar
from tests.test_app_telas_admin import criar


def imagem(formato: str = "JPEG", tamanho: tuple[int, int] = (600, 400), cor: Any = "red", **k: Any) -> bytes:
    saida = io.BytesIO()
    Image.new(k.pop("modo", "RGB"), tamanho, cor).save(saida, formato, **k)
    return saida.getvalue()


@pytest.fixture
def pasta(config_do_app: dict[str, Any], tmp_path: Path) -> Iterator[Path]:
    config_do_app["files"]["attachments_dir"] = str(tmp_path / "anexos")
    yield tmp_path / "anexos" / "fotos"


@pytest.fixture
def dentro(pasta: Path, navegador: Navegador) -> Navegador:
    navegador.entrar()
    navegador.casca()
    return navegador


def enviar(nav: Navegador, conteudo: bytes, nome: str = "eu.jpg") -> Any:
    campo = nos(nav("SystemProfileForm", "on_edit"), "TFile")[0]["props"]
    return nav.cliente.post(
        "/engine/upload?class=SystemProfileForm",
        data={"name": campo["name"], "params": json.dumps(campo["service"]["params"])},
        files={"file": (nome, conteudo)},
        headers={"X-Requested-With": "nucleo", "X-CSRF-Token": nav.csrf},
    )


def gravar(nav: Navegador, conteudo: bytes, nome: str = "eu.jpg") -> dict[str, Any]:
    resposta = enviar(nav, conteudo, nome)
    assert resposta.status_code == 200, resposta.text
    return nav(
        "SystemProfileForm", "on_save", name="Admin", login="admin", email="a@a.com.br",
        photo=resposta.json()["data"],
    )  # fmt: skip


def fotos(envelope: Any) -> list[str]:
    return [no["props"]["src"] for no in nos(envelope, "TImage") if no["props"].get("src")]


def manter_email(nav: Navegador) -> None:
    with TTransaction.open("permission"):
        pessoa = SystemUser(1)
        pessoa.email = "a@a.com.br"
        pessoa.store()


def test_envia_reduz_e_aparece_no_perfil_e_no_topo(dentro: Navegador, pasta: Path) -> None:
    manter_email(dentro)
    assert fotos(dentro("SystemProfileView", "on_load")) == [STUB]
    assert dentro.casca()["user"]["photo"] == STUB
    assert not erros(gravar(dentro, imagem()))
    with Image.open(pasta / "1.jpg") as guardada:
        assert (guardada.format, guardada.size) == ("JPEG", (256, 256))
    endereco = fotos(dentro("SystemProfileView", "on_load"))[0]
    baixada = dentro.cliente.get(endereco)
    assert baixada.status_code == 200 and baixada.content[:3] == b"\xff\xd8\xff"
    assert dentro.cliente.get(dentro.casca()["user"]["photo"]).status_code == 200


def test_endereco_nao_serve_para_outra_pessoa_nem_sem_login(dentro: Navegador) -> None:
    manter_email(dentro)
    gravar(dentro, imagem())
    endereco = dentro.casca()["user"]["photo"]
    dentro("LoginForm", "on_logout", static="1")
    assert dentro.cliente.get(endereco).status_code != 200


def test_png_transparente_vira_jpeg_de_fundo_branco(pasta: Path, tmp_path: Path) -> None:
    arquivo = tmp_path / "x"
    arquivo.write_bytes(imagem("PNG", (100, 100), (0, 0, 0, 0), modo="RGBA"))
    SystemPhotoService.store(5, arquivo)
    with Image.open(pasta / "5.jpg") as guardada:
        assert min(guardada.getpixel((10, 10))) > 250  # type: ignore[arg-type, type-var]


def test_nao_guarda_o_que_veio_no_arquivo(pasta: Path, tmp_path: Path) -> None:
    """A localização do celular e qualquer coisa colada depois da imagem não passam."""
    exif = Image.Exif()
    exif[0x010E] = "minha casa"
    arquivo = tmp_path / "x"
    arquivo.write_bytes(imagem(exif=exif) + b"<script>alert(1)</script>")
    SystemPhotoService.store(5, arquivo)
    guardado = (pasta / "5.jpg").read_bytes()
    assert b"minha casa" not in guardado and b"<script>" not in guardado and b"Exif" not in guardado


@pytest.mark.parametrize(
    ("conteudo", "aviso"),
    [
        (b"<svg xmlns='http://www.w3.org/2000/svg'/>", "JPG ou PNG"),
        (imagem("GIF"), "JPG ou PNG"),
        (imagem()[:300], "JPG ou PNG"),
        (imagem(tamanho=(20, 400)), "pequena"),
        (imagem("PNG", (4097, 60)), "grande"),
        (imagem("PNG", (8000, 5000)), "grande"),
        (imagem("PNG", (7000, 7000), 0, modo="1"), "grande"),
    ],
    ids=["svg", "gif", "cortada", "pequena", "comprida", "pontos", "bomba"],
)
def test_recusa_o_que_nao_serve(dentro: Navegador, pasta: Path, conteudo: bytes, aviso: str) -> None:
    """Com nome de JPG: quem decide é o conteúdo. Os outros dados também não são gravados."""
    manter_email(dentro)
    resposta = gravar(dentro, conteudo)
    assert aviso in textos(resposta) and not (pasta / "1.jpg").exists()
    with TTransaction.open("permission"):
        assert SystemUser(1).name != "Admin"


def test_extensao_e_tamanho_param_no_envio(dentro: Navegador) -> None:
    assert "data" not in enviar(dentro, imagem(), "eu.gif").json()
    assert "data" not in enviar(dentro, b"\xff" * (5 * 1024 * 1024 + 1)).json()


def test_tira_a_foto(dentro: Navegador, pasta: Path) -> None:
    manter_email(dentro)
    gravar(dentro, imagem())
    dentro("SystemProfileForm", "on_remove_photo", static="1")
    assert not (pasta / "1.jpg").exists() and dentro.casca()["user"]["photo"] == STUB


def test_quem_sai_do_sistema_leva_a_foto(bancos: Any, pasta: Path, tmp_path: Path) -> None:
    arquivo = tmp_path / "x"
    arquivo.write_bytes(imagem())
    with TTransaction.open("permission"):
        pessoa = SystemUser.create({"name": "Ana", "login": "ana", "active": "Y"})
        codigo = pessoa.id
        SystemPhotoService.store(codigo, arquivo)
        copia = SystemUser(codigo)
        copia.clone_user()
        assert not SystemPhotoService.exists(copia.id)
        assert SystemPhotoService.exists(codigo)
        pessoa.delete()
    assert not SystemPhotoService.exists(codigo)


def test_troca_de_foto_substitui(pasta: Path, tmp_path: Path) -> None:
    arquivo = tmp_path / "x"
    for cor in ("red", "blue"):
        arquivo.write_bytes(imagem(cor=cor))
        SystemPhotoService.store(5, arquivo)
    with Image.open(pasta / "5.jpg") as guardada:
        assert guardada.getpixel((9, 9))[2] > 200  # type: ignore[index]
    assert [p.name for p in pasta.iterdir()] == ["5.jpg"]
    with pytest.raises(ValueError):
        SystemPhotoService.store("../../x", arquivo)
    with pytest.raises(NucleoError):
        SystemPhotoService.store(5, tmp_path / "nao-existe")


_MEDIR = """
import sys, threading, psutil
from pathlib import Path
from app.service.system.SystemPhotoService import SystemPhotoService
from nucleo.core.excecoes import NucleoError

def pico():
    m = psutil.Process().memory_info()
    if hasattr(m, "peak_wset"):
        return m.peak_wset
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024

def abrir(resultados):
    try:
        resultados.append(SystemPhotoService.open(Path(sys.argv[1])).size)
    except NucleoError:
        resultados.append("recusada")

SystemPhotoService.open(Path(sys.argv[2]))  # o que carrega uma vez só não conta
antes, resultados = pico(), []
linhas = [threading.Thread(target=abrir, args=(resultados,)) for _ in range(4)]
for linha in linhas: linha.start()
for linha in linhas: linha.join()
print((pico() - antes) // 2**20, resultados)
"""


@pytest.mark.parametrize(
    ("tamanho", "resultado"),
    [((8000, 5000), "recusada"), ((4096, 4096), (256, 256))],
    ids=["bomba", "limite"],
)
def test_png_de_poucos_bytes_nao_enche_a_memoria(tmp_path: Path, tamanho: Any, resultado: Any) -> None:
    """Quatro pessoas juntas, em um processo à parte para medir só isto. Antes: 462 MB por pessoa."""
    grande, pequena = tmp_path / "grande", tmp_path / "pequena"
    grande.write_bytes(imagem("PNG", tamanho, (255, 0, 0, 128), modo="RGBA"))
    pequena.write_bytes(imagem("PNG", (100, 100)))
    comando = [sys.executable, "-c", _MEDIR, str(grande), str(pequena)]
    saida = subprocess.run(comando, capture_output=True, text=True, check=True, timeout=60).stdout
    megas, _, resultados = saida.strip().partition(" ")
    assert resultados == str([resultado] * 4)
    assert int(megas) < 100


@pytest.mark.parametrize("formato", ["JPEG", "PNG"])
@pytest.mark.parametrize("tamanho", [(4032, 3024), (3024, 4032)], ids=["deitada", "em_pe"])
def test_aceita_a_foto_comum_de_celular(tmp_path: Path, formato: str, tamanho: tuple[int, int]) -> None:
    arquivo = tmp_path / "x"
    arquivo.write_bytes(imagem(formato, tamanho))
    assert SystemPhotoService.open(arquivo).size == (256, 256)


@pytest.mark.parametrize("formato", ["JPEG", "PNG"])
def test_foto_deitada_do_celular_fica_em_pe(tmp_path: Path, formato: str) -> None:
    """O giro vem escrito no arquivo e precisa valer depois de reduzir."""
    deitada = Image.new("RGB", (3000, 2400), "red")
    deitada.paste((0, 0, 255), (0, 0, 1500, 2400))  # azul à esquerda: em pé, fica em cima
    exif = Image.Exif()
    exif[0x0112] = 6
    arquivo = tmp_path / "x"
    deitada.save(arquivo, formato, exif=exif)
    foto = SystemPhotoService.open(arquivo)
    cima: Any = foto.getpixel((128, 20))
    baixo: Any = foto.getpixel((128, 235))
    assert cima[2] > 200 > baixo[2] and baixo[0] > 200 > cima[0]


def test_reduz_fora_da_transacao(dentro: Navegador, monkeypatch: pytest.MonkeyPatch) -> None:
    manter_email(dentro)
    abertas: list[Any] = []
    original = SystemPhotoService.open

    def espiar(caminho: Path) -> Image.Image:
        abertas.append(TTransaction.get())
        return original(caminho)

    monkeypatch.setattr(SystemPhotoService, "open", espiar)
    assert not erros(gravar(dentro, imagem()))
    assert abertas == [None]


def test_quatro_pessoas_salvam_o_perfil_juntas(navegador: Navegador, pasta: Path) -> None:
    """No SQLite, 12 de 16 davam erro: a pessoa lia, outra gravava no meio e a gravação era recusada."""
    logins = [f"pessoa{i}" for i in range(4)]
    codigos = [criar(login) for login in logins]
    with TTransaction.open("permission"):
        for codigo, login in zip(codigos, logins, strict=True):
            pessoa = SystemUser(codigo)
            pessoa.email = f"{login}@a.com.br"
            pessoa.store()
    telas = []
    for login in logins:
        cliente = TestClient(navegador.cliente.app, base_url="https://testserver")
        telas.append(Navegador(cliente, navegador.senha))
        entrar(telas[-1], login)
        telas[-1].casca()
    largada = threading.Barrier(4, timeout=60)
    falhas: list[Any] = []
    situacoes: list[int] = []

    def salvar(tela: Navegador, login: str) -> None:
        try:
            for vez in range(4):
                foto = enviar(tela, imagem()).json()["data"]
                largada.wait()
                dados = {"name": f"{login} {vez}", "login": login, "email": f"{login}@a.com.br"}
                falhas.extend(erros(tela("SystemProfileForm", "on_save", photo=foto, **dados)))
                situacoes.append(tela.status)
        except Exception as erro:
            largada.abort()
            falhas.append(erro)

    linhas = [threading.Thread(target=salvar, args=par) for par in zip(telas, logins, strict=True)]
    for linha in linhas:
        linha.start()
    for linha in linhas:
        linha.join()
    assert falhas == [] and situacoes == [200] * 16
    with TTransaction.open("permission"):
        assert [SystemUser(codigo).name for codigo in codigos] == [f"{login} 3" for login in logins]
    assert all(SystemPhotoService.exists(codigo) for codigo in codigos)
