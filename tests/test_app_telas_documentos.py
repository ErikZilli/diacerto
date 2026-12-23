"""Documentos, pela rede: pastas, envio, compartilhamento, lixeira, mudança de lugar e quem não pode."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from app.model.communication.documents.SystemDocument import SystemDocument
from app.model.communication.documents.SystemDocumentUser import SystemDocumentUser
from app.model.communication.documents.SystemFolder import SystemFolder
from app.model.communication.documents.SystemFolderBookmark import SystemFolderBookmark
from app.model.communication.documents.SystemFolderGroup import SystemFolderGroup
from app.service.system.SystemDocumentUploaderService import SystemDocumentUploaderService
from nucleo.core.arquivos import nome_do_anexo
from nucleo.database import TTransaction
from tests.apoio_app import bancos, bancos_vazios
from tests.apoio_telas import Navegador, comandos, config_do_app, destino, erros, navegador, nos, textos
from tests.test_app_telas_admin import admin, criar
from tests.test_app_telas_comunicacao import abrir_como, texto_da

LISTA = "SystemDriveList"


@pytest.fixture
def ana(admin: Navegador, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Navegador:
    monkeypatch.chdir(tmp_path)  # os anexos ficam em files/, a partir da pasta atual
    criar("ana")
    criar("bia")
    return abrir_como(admin, "ana")


def pasta(nome: str, dono: int = 2, mae: int | None = None, **dados: Any) -> int:
    with TTransaction.open("communication"):
        chave = {"name": nome, "system_user_id": dono, "system_folder_parent_id": mae, "in_trash": "N"}
        return int(SystemFolder.create({**chave, **dados}).id)


def documento(titulo: str, dono: int = 2, mae: int | None = None, **dados: Any) -> int:
    with TTransaction.open("communication"):
        chave = {"title": titulo, "system_user_id": dono, "system_folder_id": mae, "in_trash": "N"}
        texto = {"content": f"Texto de {titulo}", "content_type": "text"}
        return int(SystemDocument.create({**chave, **texto, **dados}).id)


def ler(modelo: Any, id: int) -> Any:
    with TTransaction.open("communication"):
        return modelo.find(id)


def itens(envelope: dict[str, Any]) -> dict[str, list[str]]:
    """`{título: opções do menu}`."""
    visoes = nos(envelope["page"], "TIconView")
    todos = visoes[0]["props"]["items"] if visoes else []
    return {i["label"]: [m["label"] for m in i.get("menu", [])] for i in todos}


def ver(tela: Navegador, visao: str = "my", **param: Any) -> list[str]:
    return list(itens(tela(LISTA, "on_load", filter=visao, **param)))


def enviar(tela: Navegador, nome: str, dados: bytes, **param: Any) -> dict[str, Any]:
    [campo] = nos(tela("SystemDriveDocumentUploadForm", "on_new")["page"], "TFile")
    envio = tela.cliente.post(
        f"/engine/upload?class={campo['props']['service']['class']}",
        files={"file": (nome, dados)},
        data={"name": "filename", "params": json.dumps(campo["props"]["service"]["params"])},
        headers={"X-Requested-With": "nucleo", "X-CSRF-Token": tela.csrf},
    ).json()["data"]
    return tela("SystemDriveDocumentUploadForm", "on_save", static="1", filename=envio, **param)


# --- criar -----------------------------------------------------------------------------------------------


def test_envio_so_aceita_tipo_de_documento(ana: Navegador) -> None:
    [campo] = nos(ana("SystemDriveDocumentUploadForm", "on_new")["page"], "TFile")
    for nome, aceito in (
        ("a.pdf", True),
        ("A.DOCX", True),
        ("a.bin", False),
        ("sem-tipo", False),
        ("a.jsp.pdf", False),
    ):
        resposta = ana.cliente.post(
            f"/engine/upload?class={campo['props']['service']['class']}",
            files={"file": (nome, b"x")},
            data={"name": "filename", "params": json.dumps(campo["props"]["service"]["params"])},
            headers={"X-Requested-With": "nucleo", "X-CSRF-Token": ana.csrf},
        ).json()
        assert bool(resposta.get("data")) == aceito, nome


def test_icone_de_cada_tipo() -> None:
    icone = SystemDocumentUploaderService.get_font_awesome_icon
    assert icone("x/Contrato.PDF") == "far:file-pdf red"
    assert icone("foto.webp") == "far:file-image blue" and icone("notas.rtf") == "far:file-word blue"
    assert icone("sem-tipo") == icone("a.xyz") == "far:file gray"


def test_pasta_nova_e_nome_repetido(ana: Navegador) -> None:
    resposta = ana("SystemFolderForm", "on_save", static="1", name="Contratos", system_folder_parent_id="")
    assert not erros(resposta) and destino(resposta)["class"] == LISTA
    assert erros(ana("SystemFolderForm", "on_save", static="1", name="Contratos"))
    assert erros(ana("SystemFolderForm", "on_save", static="1", name=""))
    # o mesmo nome em outro lugar pode
    assert not erros(
        ana("SystemFolderForm", "on_save", static="1", name="Contratos", system_folder_parent_id="1")
    )
    assert ver(ana) == ["Contratos"] and ver(ana, path=1) == ["Voltar", "Contratos"]
    outra = pasta("Fotos")
    assert erros(ana("SystemFolderFormView", "on_save", static="1", id=outra, name="Contratos"))
    assert not erros(ana("SystemFolderFormView", "on_save", static="1", id=outra, name="Imagens"))
    assert ler(SystemFolder, outra).name == "Imagens"


@pytest.mark.parametrize(("formato", "conteudo"), [("text", "a < b\n<b>c</b>"), ("html", "<p>Oi</p>")])
def test_documento_escrito_na_tela(ana: Navegador, formato: str, conteudo: str) -> None:
    dados = {"title": "Ata", "content": conteudo, "content_type": formato}
    assert not erros(ana("SystemDriveDocumentCreateForm", "on_save", static="1", **dados))
    feito = ler(SystemDocument, 1)
    assert (feito.content, feito.content_type, feito.system_user_id) == (conteudo, formato, 2)
    assert ("Oi" if formato == "html" else "a < b") in texto_da(ana(LISTA, "on_view", id=1))
    novo = conteudo + "<script>x()</script>"
    assert not erros(ana("SystemTextDocumentEditor", "on_save", static="1", id=1, text=novo))
    assert ler(SystemDocument, 1).content == (conteudo if formato == "html" else novo)
    for falta in ("title", "content"):
        assert erros(ana("SystemDriveDocumentCreateForm", "on_save", static="1", **{**dados, falta: ""}))


def test_enviar_abrir_editar_e_excluir_arquivo(ana: Navegador) -> None:
    dentro = pasta("Notas")
    assert not erros(enviar(ana, "leia.txt", "ação".encode("cp1252"), system_folder_id=dentro))
    feito = ler(SystemDocument, 1)
    assert (feito.title, feito.system_folder_id) == ("leia.txt", dentro)
    arquivo = Path(feito.filename)
    assert arquivo.is_file() and nome_do_anexo(feito.filename) == "leia.txt"
    aberto = ana(LISTA, "on_view", id=1)
    assert "ação" in texto_da(aberto)
    [link] = [n for n in nos(aberto["page"], "TElement") if n["props"].get("tag") == "a"]
    assert ana.cliente.get(link["props"]["attributes"]["href"]).content == "ação".encode("cp1252")
    assert not erros(ana("SystemTextDocumentEditor", "on_save", static="1", id=1, text="não"))
    assert arquivo.read_bytes() == "não".encode()
    assert erros(ana(LISTA, "permanently_delete", static="1", type="file", id=1))  # fora da lixeira
    ana(LISTA, "on_trash", static="1", type="file", id=1)
    pergunta = ana(LISTA, "on_permanently_delete", static="1", type="file", id=1)
    assert comandos(pergunta, "question")
    assert not erros(ana(LISTA, "permanently_delete", static="1", type="file", id=1))
    assert ler(SystemDocument, 1) is None and not arquivo.exists() and nome_do_anexo(arquivo) is None


def test_abrir_cada_tipo(ana: Navegador) -> None:
    enviar(ana, "foto.PNG", b"\x89PNG", title="Foto")
    enviar(ana, "contrato.pdf", b"%PDF")
    aberta = ana(LISTA, "on_open", static="1", type="file", id=1)
    assert destino(aberta)["method"] == "on_view"
    [imagem] = [
        n for n in nos(ana(LISTA, "on_view", id=1)["page"], "TElement") if n["props"].get("tag") == "img"
    ]
    assert ana.cliente.get(imagem["props"]["attributes"]["src"]).content == b"\x89PNG"
    baixa = ana(LISTA, "on_open", static="1", type="file", id=2)
    [comando] = comandos(baixa, "redirect")
    assert ana.cliente.get(comando["url"]).content == b"%PDF"
    assert erros(ana("SystemTextDocumentEditor", "on_edit", id=2))
    with TTransaction.open("communication"):
        Path(SystemDocument.find(2).filename).unlink()
    assert erros(ana(LISTA, "on_open", static="1", type="file", id=2))


# --- visões ----------------------------------------------------------------------------------------------


def test_visoes_busca_e_caminho(ana: Navegador) -> None:
    contratos, dela = pasta("Contratos"), pasta("Escalas", dono=3)
    anos = pasta("2026", mae=contratos)
    documento("Aluguel", mae=anos)
    documento("Solto")
    documento("Segredo", dono=3)
    documento("Janeiro", dono=3, mae=dela)
    with TTransaction.open("communication"):
        SystemFolderGroup.create({"system_folder_id": dela, "system_group_id": 2})
        SystemFolderBookmark.create({"system_folder_id": dela, "system_user_id": 2})
    assert ver(ana) == ["Contratos", "Solto"]
    dentro = ana(LISTA, "on_load", path=anos)
    assert list(itens(dentro)) == ["Voltar", "Aluguel"]
    [caminho] = nos(dentro["page"], "TBreadCrumb")
    assert [i["label"] for i in caminho["props"]["items"]] == ["Meus documentos", "Contratos", "2026"]
    assert (
        destino(ana(LISTA, "on_open", static="1", type="folder_back", id=anos))["params"]["path"] == contratos
    )
    assert list(itens(ana(LISTA, "on_search", name="ALU"))) == ["Aluguel"]
    assert list(itens(ana(LISTA))) == ["Aluguel"]  # volta para onde estava
    assert ver(ana, "shared") == ["Escalas"] and ver(ana, "bookmark") == ["Escalas"]
    assert ver(ana, "shared", path=dela) == ["Voltar", "Janeiro"]
    ver(ana, "shared")
    assert list(itens(ana(LISTA, "on_search", name="jan"))) == ["Janeiro"]
    assert "Segredo" not in textos(ana(LISTA, "on_search", name="s"))
    assert ver(ana, "inventada") == ["Contratos", "Solto"]


def test_menu_de_cada_item(ana: Navegador) -> None:
    documento("Meu")
    dele = documento("Dele", dono=3)
    documento("Velho", in_trash="Y")
    with TTransaction.open("communication"):
        SystemDocumentUser.create({"document_id": dele, "system_user_id": 2})
    [meu] = itens(ana(LISTA, "on_load", filter="my")).values()
    assert meu == ["Abrir", "Pôr nos favoritos", "Compartilhar", "Propriedades", "Mandar para a lixeira"]
    [outro] = itens(ana(LISTA, "on_load", filter="shared")).values()
    assert outro == ["Abrir", "Pôr nos favoritos", "Propriedades"]
    [lixo] = itens(ana(LISTA, "on_load", filter="trash")).values()
    assert lixo == ["Tirar da lixeira", "Excluir de vez"]
    for _ in range(2):
        ana(LISTA, "on_bookmark", static="1", type="file", id=dele)
    assert ver(ana, "bookmark") == ["Dele"]
    ana(LISTA, "on_remove_bookmark", static="1", type="file", id=dele)
    assert ver(ana, "bookmark") == []


# --- lixeira e mudança de lugar --------------------------------------------------------------------------


def test_lixeira_da_pasta_leva_o_conteudo(ana: Navegador) -> None:
    fora = pasta("Fora")
    dentro = pasta("Dentro", mae=fora)
    nota = documento("Nota", mae=dentro)
    ana(LISTA, "on_trash", static="1", type="folder", id=dentro)
    ana(LISTA, "on_trash", static="1", type="folder", id=fora)
    assert ver(ana) == [] and ver(ana, "trash") == ["Dentro", "Fora"]
    assert list(itens(ana(LISTA, "on_search", name="nota"))) == []
    ana(LISTA, "on_remove_trash", static="1", type="folder", id=dentro)
    assert ler(SystemFolder, dentro).system_folder_parent_id is None  # a de fora continua na lixeira
    assert ver(ana) == ["Dentro"] and ver(ana, path=dentro) == ["Voltar", "Nota"]
    ana(LISTA, "on_trash", static="1", type="folder", id=dentro)
    assert not erros(ana(LISTA, "permanently_delete", static="1", type="folder", id=dentro))
    assert ler(SystemDocument, nota) is None


def test_mover(ana: Navegador) -> None:
    a = pasta("A")
    b = pasta("B", mae=a)
    nota = documento("Nota")

    def mover(tipo: str, id: int, alvo: str, id_do_alvo: int) -> dict[str, Any]:
        origem = {"source_type": tipo, "source_id": id}
        return ana(LISTA, "on_drag_move", static="1", target_type=alvo, target_id=id_do_alvo, **origem)

    assert not erros(mover("file", nota, "folder", b)) and ler(SystemDocument, nota).system_folder_id == b
    assert (
        not erros(mover("file", nota, "folder_back", b)) and ler(SystemDocument, nota).system_folder_id == a
    )
    assert not erros(mover("folder", b, "folder_back", a))
    assert ler(SystemFolder, b).system_folder_parent_id is None
    assert not erros(mover("folder", b, "folder", a))
    for alvo in (a, b):  # nela mesma, ou em uma de dentro
        assert erros(mover("folder", a, "folder", alvo))
    dela = pasta("Dela", dono=3)
    lixo = pasta("Lixo", in_trash="Y")
    assert erros(mover("file", nota, "folder", dela)) and erros(mover("file", nota, "folder", lixo))
    with TTransaction.open("communication"):
        SystemFolderGroup.create({"system_folder_id": dela, "system_group_id": 2})
    assert erros(mover("file", nota, "folder", dela))  # ver não é gravar


# --- compartilhar ----------------------------------------------------------------------------------------


@pytest.mark.parametrize("tipo", ["file", "folder"])
def test_compartilhar_e_parar(ana: Navegador, tipo: str) -> None:
    tela = "SystemDocumentShareForm" if tipo == "file" else "SystemFolderShareForm"
    id = documento("Plano") if tipo == "file" else pasta("Plano")
    aberta = ana(tela, "on_edit", id=id)
    [_, pessoas] = nos(aberta["page"], "TCheckList")
    assert "ana" not in json.dumps(pessoas) and "bia" in json.dumps(pessoas).lower()
    assert not erros(ana(tela, "on_save", static="1", id=id, group_list=[], user_list=["3", "999"]))
    item = ler(SystemDocument if tipo == "file" else SystemFolder, id)
    with TTransaction.open("communication"):
        assert item.get_system_users() == {3: 3}
    abrir_como(ana, "bia")
    assert ver(ana, "shared") == ["Plano"]
    assert erros(ana(tela, "on_edit", id=id))
    assert erros(ana(tela, "on_save", static="1", id=id, user_list=["3"]))
    abrir_como(ana, "ana")
    ana(tela, "on_save", static="1", id=id, group_list=["2"], user_list=[])
    abrir_como(ana, "bia")
    assert ver(ana, "shared") == ["Plano"]
    abrir_como(ana, "ana")
    ana(tela, "on_save", static="1", id=id, group_list=[], user_list=[])
    abrir_como(ana, "bia")
    assert ver(ana, "shared") == []


# --- quem não pode ---------------------------------------------------------------------------------------


def test_o_que_e_de_outra_pessoa_nao_abre_nem_muda(ana: Navegador) -> None:
    doc, dela = documento("Segredo", dono=3), pasta("Cofre", dono=3)
    lixo = documento("Lixo", dono=3, in_trash="Y")
    with TTransaction.open("communication"):
        SystemDocumentUser.create({"document_id": lixo, "system_user_id": 2})
    pedidos: list[tuple[str, str, dict[str, Any]]] = [
        (LISTA, "on_load", {"path": dela}),
        (LISTA, "on_view", {"id": doc}),
        (LISTA, "on_view", {"id": lixo}),
        ("SystemDocumentFormWindow", "on_edit", {"id": doc}),
        ("SystemDocumentFormWindow", "on_save", {"static": "1", "id": doc, "title": "x"}),
        ("SystemFolderFormView", "on_edit", {"id": dela}),
        ("SystemFolderFormView", "on_save", {"static": "1", "id": dela, "name": "x"}),
        ("SystemTextDocumentEditor", "on_edit", {"id": doc}),
        ("SystemTextDocumentEditor", "on_save", {"static": "1", "id": doc, "text": "x"}),
        ("SystemDocumentShareForm", "on_save", {"static": "1", "id": doc, "user_list": ["2"]}),
        ("SystemFolderForm", "on_save", {"static": "1", "name": "x", "system_folder_parent_id": dela}),
        (
            "SystemDriveDocumentCreateForm",
            "on_save",
            {"static": "1", "title": "x", "content": "x", "system_folder_id": dela},
        ),
    ]
    metodos = "on_open on_bookmark on_remove_bookmark on_trash on_remove_trash on_permanently_delete"
    for metodo in f"{metodos} permanently_delete".split():
        pedidos += [(LISTA, metodo, {"static": "1", "type": "file", "id": doc})]
        pedidos += [(LISTA, metodo, {"static": "1", "type": "folder", "id": dela})]
    for classe, metodo, dados in pedidos:
        resposta = ana(classe, metodo, **dados)
        assert erros(resposta), (classe, metodo, dados)
        assert "Segredo" not in textos(resposta) and "Cofre" not in textos(resposta)
    with TTransaction.open("communication"):
        assert (SystemDocument.count(), SystemFolder.count()) == (2, 1)
        assert (SystemDocument.find(doc).title, SystemDocument.find(doc).in_trash) == ("Segredo", "N")


def test_compartilhado_le_mas_nao_muda(ana: Navegador) -> None:
    doc = documento("Aviso", dono=3)
    with TTransaction.open("communication"):
        SystemDocumentUser.create({"document_id": doc, "system_user_id": 2})
    aberto = ana(LISTA, "on_view", id=doc)
    assert "Texto de Aviso" in texto_da(aberto) and "Editar" not in textos(aberto)
    ficha = ana("SystemDocumentFormWindow", "on_edit", id=doc)
    assert not erros(ficha) and "Salvar" not in textos(ficha)
    assert erros(ana("SystemDocumentFormWindow", "on_save", static="1", id=doc, title="x"))
    assert erros(ana("SystemTextDocumentEditor", "on_edit", id=doc))
    assert erros(ana(LISTA, "on_trash", static="1", type="file", id=doc))


def test_salvar_propriedades_nao_muda_o_resto(ana: Navegador) -> None:
    doc = documento("Ata")
    invasor = {"system_user_id": 3, "filename": "files/x", "content": "y", "in_trash": "Y"}
    dados = {"static": "1", "id": doc, "title": "Ata nova", "description": "d", **invasor}
    assert not erros(ana("SystemDocumentFormWindow", "on_save", **dados))
    feito = ler(SystemDocument, doc)
    assert (feito.title, feito.system_user_id, feito.filename) == ("Ata nova", 2, None)
    assert (feito.content, feito.in_trash) == ("Texto de Ata", "N")
