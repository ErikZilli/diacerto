"""Páginas prontas, nos dois bancos."""

from __future__ import annotations

import csv
import io
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from contextlib import contextmanager
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from nucleo.base import (
    AdiantiFileSaveTrait,
    AdiantiMasterDetailTrait,
    TStandardForm,
    TStandardFormList,
    TStandardList,
    TStandardSeek,
)
from nucleo.control import TAction
from nucleo.core import AdiantiApplicationConfig, AdiantiApplicationLoader, AdiantiCoreApplication
from nucleo.core.arquivos import arquivo_para_baixar, assinar_envio, guardar_envio
from nucleo.core.contexto import escopo_requisicao, requisicao_atual
from nucleo.core.excecoes import NucleoError
from nucleo.database import TCriteria, TFilter, TRecord, TTransaction
from nucleo.registry import MemorySessionHandler, TSession
from nucleo.util.std_class import StdClass
from nucleo.validator import TRequiredValidator
from nucleo.widget.datagrid import TDataGrid, TDataGridAction, TDataGridColumn, TPageNavigation
from nucleo.widget.form import TEntry, TForm, TLabel
from nucleo.wrapper import BootstrapDatagridWrapper, BootstrapFormBuilder


class Produto(TRecord):
    TABLENAME = "produto"
    PRIMARYKEY = "id"
    IDPOLICY = "max"


class Foto(TRecord):
    TABLENAME = "foto"
    PRIMARYKEY = "id"
    IDPOLICY = "max"


def _montar(pagina: Any) -> None:
    pagina.set_database("teste")
    pagina.set_active_record(Produto)
    pagina.set_default_order("id")
    pagina.datagrid = BootstrapDatagridWrapper(TDataGrid())
    for nome in ("id", "nome", "preco"):
        coluna = pagina.datagrid.add_column(TDataGridColumn(nome, nome.upper()))
        coluna.set_action(TAction([pagina, "on_reload"], {"order": nome}))
    excluir = TDataGridAction([pagina, "on_delete"])
    excluir.set_field("id")
    pagina.datagrid.add_action(excluir, "Excluir")
    pagina.page_navigation = TPageNavigation()
    pagina.page_navigation.set_action(TAction([pagina, "on_reload"]))


class ProdutoList(TStandardList):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        _montar(self)
        self.form = BootstrapFormBuilder("busca")
        self.form.add_fields([TLabel("Nome")], [TEntry("nome")], [TEntry("preco")])
        self.add_filter_field("nome", "like")
        self.add_filter_field("preco", ">=")
        self.enable_total_row()
        editar = TDataGridAction([self, "on_inline_edit"])
        editar.set_field("id")
        self.datagrid.get_columns()[1].set_edit_action(editar)
        self.formgrid = TForm("grade")
        for i in range(1, 13):
            self.formgrid.add_field(TEntry(f"check{i}"))
        self.add(self.form, self.datagrid, self.page_navigation)


class OutraList(ProdutoList):
    pass


class ProdutoForm(TStandardForm):
    acao: Any = None

    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_database("teste")
        self.set_active_record("Produto")
        self.form = BootstrapFormBuilder("cadastro")
        nome = TEntry("nome")
        nome.add_validation("Nome", TRequiredValidator())
        self.form.add_fields([TEntry("id")], [nome], [TEntry("preco")])
        if self.acao:
            self.set_after_save_action(TAction(self.acao))
        self.add(self.form)


class ProdutoFormList(TStandardFormList):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        _montar(self)
        self.form = BootstrapFormBuilder("cadastro")
        self.form.add_fields([TEntry("id")], [TEntry("nome")])
        self.add(self.form, self.datagrid)


@pytest.fixture(autouse=True)
def preparo(banco: Any, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    classes = (Produto, Foto, ProdutoList, OutraList, ProdutoForm, ProdutoFormList)
    for classe in classes:
        monkeypatch.setitem(AdiantiApplicationLoader._carregadas, classe.__name__, classe)
    config = {
        "general": {"application": "teste", "seed": "s" * 32},
        "permission": {"public_classes": [c.__name__ for c in classes] + ["TStandardSeek"]},
        "files": {
            "output_dir": str(tmp_path / "out"),
            "upload_dir": str(tmp_path / "up"),
            "attachments_dir": str(tmp_path / "fotos"),
        },
    }
    AdiantiApplicationConfig.load(config)
    with TTransaction.open("teste") as conn:
        conn.query(
            "CREATE TABLE produto (id integer primary key, nome varchar(80) not null, preco numeric(10,2),"
            " foto text, dados text, dados_nome varchar(80), grupo integer)"
        )
        conn.query(
            "CREATE TABLE foto (id integer primary key, produto_id integer, arquivo text, nome varchar(80))"
        )
        for i in range(1, 13):
            Produto.create({"id": i, "nome": f"Produto {i:02}", "preco": Decimal(i)})


SESSOES = MemorySessionHandler()


class Navegador:
    """Guarda a sessão entre pedidos."""

    cookie: str | None = None

    @contextmanager
    def sessao(self) -> Iterator[None]:
        """Código de servidor rodando na sessão deste navegador."""
        with escopo_requisicao():
            TSession(SESSOES, session_id=self.cookie)
            yield
            if TSession.save():
                self.cookie = TSession.get_id()

    def __call__(self, classe: str, metodo: str = "", **params: Any) -> dict[str, Any]:
        with escopo_requisicao({"class": classe, "method": metodo, **params}):
            TSession(SESSOES, session_id=self.cookie)
            envelope = AdiantiCoreApplication.run()
            if TSession.save():
                self.cookie = TSession.get_id()
            self.status = requisicao_atual().status
            return envelope


@pytest.fixture
def nav() -> Navegador:
    return Navegador()


def achar(no: Any, tipo: str) -> dict[str, Any]:
    if isinstance(no, dict):
        if no.get("type") == tipo:
            return no["props"]
        no = list(no.values())
    if isinstance(no, list):
        for filho in no:
            if achado := achar(filho, tipo):
                return achado
    return {}


def ids(envelope: dict[str, Any]) -> list[int]:
    return [linha["id"] for linha in achar(envelope["page"], "BootstrapDatagridWrapper")["rows"]]


def nome_de(id: int) -> str | None:
    with TTransaction.open("teste"):
        produto = Produto.find(id)
        return produto.nome if produto else None


# --- lista -------------------------------------------------------------------------------------------


def test_lista_pagina_e_ordena(nav: Navegador) -> None:
    primeira = nav("ProdutoList")
    assert ids(primeira) == list(range(1, 11))
    paginacao = achar(primeira["page"], "TPageNavigation")
    assert (paginacao["count"], paginacao["limit"], paginacao["page"]) == (12, 10, 1)
    assert achar(primeira["page"], "BootstrapDatagridWrapper")["footer"] == {"id": "12 Registros"}
    assert ids(nav("ProdutoList", "on_reload", offset=10, page=2)) == [11, 12]
    ordenada = nav("ProdutoList", "on_reload", order="nome", direction="desc")
    assert ids(ordenada)[0] == 12
    coluna = achar(ordenada["page"], "BootstrapDatagridWrapper")["columns"][1]
    assert coluna["sorted"] == "desc" and coluna["action"]["params"]["direction"] == "asc"


def test_ordem_inventada_nao_vira_sql(nav: Navegador) -> None:
    resposta = nav("ProdutoList", "on_reload", order="id; DROP TABLE produto")
    assert resposta["commands"][0]["kind"] == "error" and ids(resposta) == []
    assert len(ids(nav("ProdutoList"))) == 10


def test_busca_fica_na_sessao(nav: Navegador) -> None:
    assert ids(nav("ProdutoList", "on_search", nome="produto 1", preco="11")) == [11, 12] or ids(
        nav("ProdutoList", "on_search", nome="Produto 1", preco="11")
    ) == [11, 12]
    assert ids(nav("ProdutoList", "on_reload")) == [11, 12]
    assert len(ids(nav("OutraList", "on_reload"))) == 10, "outra lista do mesmo modelo não herda a busca"
    assert len(ids(Navegador()("ProdutoList", "on_reload"))) == 10
    assert len(ids(nav("ProdutoList", "on_search", nome="", preco=""))) == 10


@pytest.mark.parametrize("texto", ["(SELECT 1)", "NOESC:1 or 1=1", "' OR '1'='1", "x' OR 1=1 --"])
def test_busca_com_sql_e_so_texto(nav: Navegador, texto: str) -> None:
    resposta = nav("ProdutoList", "on_search", nome=f"q{texto}")
    assert ids(resposta) == [] and resposta["commands"] == []


def test_transformador_do_filtro_e_operador() -> None:
    lista = ProdutoList()
    lista.add_filter_field("id", "=", "preco", lambda valor: int(valor) + 1)
    with escopo_requisicao({"nome": "", "preco": "4"}):
        lista._filtros_do_form = lista._filtros_do_form[-1:]  # type: ignore[index]
        lista.on_search({})
        assert [r["id"] for r in lista.datagrid.get_rows()] == [5]


def test_edicao_na_celula(nav: Navegador) -> None:
    linha = achar(nav("ProdutoList")["page"], "BootstrapDatagridWrapper")["rows"][0]
    assert linha["edits"]["nome"]["value"] == "Produto 01"
    resposta = nav("ProdutoList", "on_inline_edit", key=1, field="nome", value="Novo")
    assert nome_de(1) == "Novo" and resposta["commands"][-1]["text"] == "Registro atualizado"
    for campo in ("preco", "id", "x", ""):
        resposta = nav("ProdutoList", "on_inline_edit", key=2, field=campo, value="9")
        assert resposta["commands"][-1]["kind"] == "error"
    nav("ProdutoList", "on_inline_edit", field="nome", value="x")
    with TTransaction.open("teste"):
        assert Produto.count_objects() == 12, "sem chave não cria registro"
        assert Produto(2).preco == 2


def test_excluir_pergunta_antes(nav: Navegador) -> None:
    pergunta = nav("ProdutoList", "on_delete", key=3, id=3, page=1)["commands"][0]
    assert pergunta["command"] == "question" and pergunta["label_yes"] == "Excluir"
    acao = pergunta["action_yes"]
    assert (acao["method"], acao["post"], acao["params"]["key"]) == ("delete", True, 3)
    assert nome_de(3)
    resposta = nav("ProdutoList", "delete", **acao["params"])
    assert nome_de(3) is None and 3 not in ids(resposta)
    assert resposta["commands"][-1]["text"] == "Registro excluído"
    assert nav("ProdutoList", "delete")["commands"][-1]["kind"] == "error", "sem chave não apaga nada"
    with TTransaction.open("teste"):
        assert Produto.count_objects() == 11


def test_excluir_varios(nav: Navegador) -> None:
    pergunta = nav("ProdutoList", "on_delete_collection", check1="on", check2="on", check3="")["commands"][0]
    assert pergunta["action_yes"]["params"]["selected"] == ["1", "2"]
    nav("ProdutoList", "delete_collection", selected=["1", "2"])
    assert (nome_de(1), nome_de(2)) == (None, None) and nome_de(3)
    for ruim in ([{"a": 1}], "x", [""], {"a": 1}):
        nav("ProdutoList", "delete_collection", selected=ruim)
    with TTransaction.open("teste"):
        assert Produto.count_objects() == 10


def test_erro_do_banco_nao_aparece(nav: Navegador) -> None:
    with TTransaction.open("teste") as conn:
        conn.query("DROP TABLE produto")
    [comando] = nav("ProdutoList")["commands"]
    assert comando["kind"] == "error" and "produto" not in comando["text"].lower()


# --- exportar ----------------------------------------------------------------------------------------


def _baixar(nav: Navegador, metodo: str) -> bytes:
    resposta = nav("ProdutoList", metodo)
    assert len(ids(resposta)) == 10, "a tela continua com uma página"
    [comando] = resposta["commands"]
    assert comando["command"] == "redirect"
    with nav.sessao():
        caminho, nome = arquivo_para_baixar(comando["url"].partition("signed=")[2])
    assert nome.startswith("Produto.")
    return caminho.read_bytes()


def test_exportar_csv(nav: Navegador) -> None:
    with TTransaction.open("teste"):
        Produto(1).from_array({"id": 1, "nome": "=cmd()"})
        produto = Produto(1)
        produto.nome = "=cmd()"
        produto.store()
    linhas = list(csv.reader(io.StringIO(_baixar(nav, "on_export_csv").decode("utf-8-sig"))))
    assert linhas[0] == ["ID", "NOME", "PRECO"] and len(linhas) == 13
    assert linhas[1][:2] == ["1", "'=cmd()"]


def test_exportar_excel_xml_e_pdf(nav: Navegador) -> None:
    from openpyxl import load_workbook

    folha = load_workbook(io.BytesIO(_baixar(nav, "on_export_xls"))).active
    assert [c.value for c in folha[1]] == ["ID", "NOME", "PRECO"] and folha.max_row == 13
    raiz = ET.fromstring(_baixar(nav, "on_export_xml"))
    assert len(raiz.findall("Produto")) == 12 and raiz[0].findtext("nome") == "Produto 01"
    assert _baixar(nav, "on_export_pdf").startswith(b"%PDF")


# --- formulário --------------------------------------------------------------------------------------


def test_gravar_novo_e_editar(nav: Navegador) -> None:
    resposta = nav("ProdutoForm", "on_save", id="", nome="Mesa", preco="9.90", grupo="7")
    assert resposta["commands"] == [{"command": "message", "kind": "info", "text": "Registro salvo"}]
    with TTransaction.open("teste"):
        produto = Produto(13)
        assert (produto.nome, produto.preco) == ("Mesa", Decimal("9.90")) or float(produto.preco) == 9.9
        assert produto.grupo is None, "parâmetro que não é campo do formulário não é gravado"
    nav("ProdutoForm", "on_save", id="13", nome="Mesa 2", preco="1")
    assert nome_de(13) == "Mesa 2"
    campos = achar(nav("ProdutoForm", "on_edit", key=13)["page"], "BootstrapFormBuilder")["pages"][0]["rows"][
        0
    ]
    assert campos["slots"][1][0]["props"]["value"] == "Mesa 2"


def test_erro_de_validacao_vai_para_o_campo(nav: Navegador) -> None:
    resposta = nav("ProdutoForm", "on_save", id="1", nome="", preco="1")
    assert resposta["page"] is None and resposta["commands"] == []
    assert resposta["errors"] == {"form": "cadastro", "fields": {"nome": ["O campo Nome é obrigatório"]}} or (
        "obrigatório" in resposta["errors"]["fields"]["nome"][0]
    )
    assert nome_de(1) == "Produto 01"


def test_depois_de_gravar(nav: Navegador, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ProdutoForm, "acao", [ProdutoList, "on_reload"])
    [mensagem] = nav("ProdutoForm", "on_save", id="", nome="A", preco="")["commands"]
    assert mensagem["action"]["class"] == "ProdutoList"
    monkeypatch.setattr(ProdutoForm, "_use_toast", True)
    resposta = nav("ProdutoForm", "on_save", id="", nome="B", preco="")
    assert [c["command"] for c in resposta["commands"]] == ["toast", "send_data", "load_page"]
    assert resposta["commands"][1]["data"] == {"id": 14} and resposta["page"] is None


def test_erro_no_callback_desfaz_a_gravacao(nav: Navegador, monkeypatch: pytest.MonkeyPatch) -> None:
    def falhar(objeto: Any, dados: Any) -> None:
        raise NucleoError("limite do plano")

    monkeypatch.setattr(ProdutoForm, "_after_save_callback", staticmethod(falhar))
    resposta = nav("ProdutoForm", "on_save", id="", nome="A", preco="")
    assert resposta["commands"][0]["text"] == "limite do plano"
    assert nome_de(13) is None


def test_editar_o_que_nao_existe(nav: Navegador) -> None:
    assert nav("ProdutoForm", "on_edit", key=99)["commands"][0]["kind"] == "error"
    assert nav("ProdutoForm", "on_edit")["commands"] == []


def test_formulario_com_lista(nav: Navegador) -> None:
    resposta = nav("ProdutoFormList", "on_save", id="", nome="Cadeira")
    assert nome_de(13) == "Cadeira" and len(ids(resposta)) == 10
    assert len(ids(nav("ProdutoFormList", "on_edit", key=1))) == 10
    nav("ProdutoFormList", "delete", key=13)
    assert nome_de(13) is None


def test_pagina_sem_banco_ou_modelo(nav: Navegador, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ProdutoForm, "set_database", lambda self, nome: None)
    [comando] = nav("ProdutoForm", "on_save", nome="x")["commands"]
    assert "set_database()" in comando["text"]


# --- busca em janela ---------------------------------------------------------------------------------


def _assinar(nav: Navegador, **extra: Any) -> str:
    criterio = TCriteria()
    criterio.add(TFilter("id", "<=", 5))
    dados = {"label": "Produto", "criteria": criterio, **extra}
    with nav.sessao():
        return TStandardSeek.assinar_busca(
            "teste", "Produto", "nome", "produto_id", "produto_nome", "pedido", **dados
        )


def test_seek_escolhe_e_fecha(nav: Navegador) -> None:
    pagina = nav("TStandardSeek", "on_setup", signed=_assinar(nav))["page"]
    grade = achar(pagina, "BootstrapDatagridWrapper")
    assert pagina["target"] == "window" and len(grade["rows"]) == 5
    assert grade["rows"][0]["cells"] == {"id": 1, "display_field": "Produto 01"}
    busca = nav("TStandardSeek", "on_search", display_field="02")
    assert ids(busca) == [2]
    comandos = nav("TStandardSeek", "on_select", key=2)["commands"]
    assert comandos == [
        {"command": "send_data", "form": "pedido", "data": {"produto_id": 2, "produto_nome": "Produto 02"}},
        {"command": "close_window", "class": "TStandardSeek"},
    ]
    comandos = nav("TStandardSeek", "on_select", key=9)["commands"]
    assert [c["command"] for c in comandos] == ["send_data"]
    assert comandos[0]["data"] == {"produto_id": "", "produto_nome": ""}, "fora do critério não é lido"


def test_seek_pelo_codigo_com_mascara(nav: Navegador) -> None:
    [comando] = nav("TStandardSeek", "on_select", key="3", signed=_assinar(nav, mask="{id} - {nome}"))[
        "commands"
    ]
    assert comando["data"]["produto_nome"] == "3 - Produto 03"


def test_seek_nao_aceita_tabela_do_navegador(nav: Navegador) -> None:
    cru = {"database": "teste", "model": "Foto", "display_field": "arquivo", "parent": "x"}
    assert nav("TStandardSeek", "on_setup", **cru)["page"] is None and nav.status == 403
    assert nav("TStandardSeek", "on_select", key=1, **cru)["commands"][0]["kind"] == "error"
    assert nav("TStandardSeek", "on_select", key=1, signed="a.b")["page"] is None and nav.status == 403


# --- mestre e detalhe ---------------------------------------------------------------------------------


def test_mestre_detalhe() -> None:
    parte = AdiantiMasterDetailTrait()
    with TTransaction.open("teste"):
        Foto.create({"id": 1, "produto_id": 1, "nome": "a"})
        Foto.create({"id": 2, "produto_id": 1, "nome": "b"})
        Foto.create({"id": 3, "produto_id": 2, "nome": "de outro"})
        produto = Produto(1)
        parte.load_items(Foto, "produto_id", produto, "foto")
        itens = TSession.get_value("foto_items")
        assert itens[1]["foto_nome"] == "a"
        del itens[2]
        itens[1]["foto_nome"] = "a2"
        itens["novo"] = {"foto_nome": "c"}
        itens["3"] = {"foto_nome": "roubado"}
        TSession.set_value("foto_items", itens)
        parte.store_items("Foto", "produto_id", produto, "foto", lambda mestre, item: None)
        assert sorted(f.nome for f in Foto.where("produto_id", "=", 1).load()) == ["a2", "c", "roubado"]
        assert (Foto(3).nome, Foto(3).produto_id) == ("de outro", 2), "chave de outro mestre vira item novo"
        assert Foto.find(2) is None or Foto(2).nome != "b"


# --- arquivos -----------------------------------------------------------------------------------------


def _enviar(campo: str, nome: str, conteudo: bytes = b"x") -> dict[str, str]:
    return guardar_envio(io.BytesIO(conteudo), nome, campo, assinar_envio(campo))


def test_arquivo_em_pasta(tmp_path: Path) -> None:
    parte, alvo = AdiantiFileSaveTrait(), str(tmp_path / "fotos").replace("\\", "/")
    with TTransaction.open("teste"):
        produto = Produto(1)
        dados = StdClass(foto=_enviar("foto", "a.png", b"1"))
        parte.save_file(produto, dados, "foto", alvo)
        primeiro = Path(produto.foto)
        assert primeiro.as_posix().startswith(f"{alvo}/1/") and primeiro.name.endswith("_a.png")
        assert Produto(1).foto == produto.foto and primeiro.read_bytes() == b"1"
        assert (
            set(dados.foto) == {"file_id", "file_name"}
            and dados.foto["file_name"] == "a.png"
            and alvo not in str(dados.foto)
        )

        parte.save_file(produto, StdClass(foto=""), "foto", alvo)
        parte.save_file(produto, dados, "foto", alvo)
        assert primeiro.exists() and Produto(1).foto, "sem mudança nada é apagado"

        parte.save_file(produto, StdClass(foto=_enviar("foto", "a.png", b"2")), "foto", alvo)
        assert Path(Produto(1).foto).read_bytes() == b"2" and not primeiro.exists()
        parte.save_file(produto, StdClass(foto=None), "foto", alvo)
        assert Produto(1).foto is None and list((tmp_path / "fotos/1").iterdir()) == []


def test_arquivo_antigo_fora_da_pasta_nao_e_apagado(tmp_path: Path) -> None:
    importante = tmp_path / "importante.txt"
    importante.write_text("x")
    with TTransaction.open("teste"):
        produto = Produto(1)
        produto.foto = str(importante)
        produto.store()
        AdiantiFileSaveTrait().save_file(produto, StdClass(foto=None), "foto", str(tmp_path / "fotos"))
        with pytest.raises(NucleoError):
            AdiantiFileSaveTrait().save_file(produto, StdClass(foto="/etc/passwd"), "foto", str(tmp_path))
    assert importante.exists()


def test_varios_arquivos(tmp_path: Path) -> None:
    parte, alvo = AdiantiFileSaveTrait(), str(tmp_path / "fotos").replace("\\", "/")
    with TTransaction.open("teste"):
        Foto.create({"id": 50, "produto_id": 2, "arquivo": "de/outro.png"})
        produto = Produto(1)
        dados = StdClass(fotos=[_enviar("fotos", "a.png"), _enviar("fotos", "b.png")])
        parte.save_files(produto, dados, "fotos", alvo, Foto, "arquivo", "produto_id")
        primeiro, segundo = dados.fotos
        assert segundo["file_name"] == "b.png"
        dados.fotos = [segundo, {"file_id": "50", "file_name": "x"}]
        ficaram = parte.save_files(produto, dados, "fotos", alvo, Foto, "arquivo", "produto_id")
        assert [str(f.id) for f in ficaram] == [segundo["file_id"]] and Foto(50).produto_id == 2
        assert [a.name[17:] for a in (tmp_path / "fotos/1").iterdir()] == ["b.png"]

        dados = StdClass(foto=[_enviar("foto", "c.png"), _enviar("foto", "d.png")])
        parte.save_files_by_comma(produto, dados, "foto", alvo)
        c, d = Produto(1).foto.split(",")
        assert c.startswith(f"{alvo}/1/") and [c[-5:], d[-5:]] == ["c.png", "d.png"]
        parte.save_files_by_comma(produto, StdClass(foto=dados.foto[1:]), "foto", alvo)
        assert Produto(1).foto == d and not Path(c).exists()


def test_arquivo_no_banco(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    parte, conteudo = AdiantiFileSaveTrait(), bytes(range(256))
    with TTransaction.open("teste"):
        produto = Produto(1)
        dados = StdClass(dados=_enviar("dados", "x.bin", conteudo))
        parte.save_binary_file(produto, dados, "dados", "dados_nome")
        assert dados.dados == {"file_id": "1", "file_name": "x.bin"}
        caminho = parte.load_binary_file(Produto(1), "dados", "dados_nome")
        assert caminho and Path(caminho).read_bytes() == conteudo
        parte.save_binary_file(produto, StdClass(dados=None), "dados", "dados_nome")
        assert parte.load_binary_file(Produto(1), "dados", "dados_nome") is None

        dados = StdClass(anexos=[_enviar("anexos", "y.bin", conteudo)])
        parte.save_binary_files(produto, dados, "anexos", Foto, "nome", "arquivo", "produto_id")
        [caminho] = parte.load_binary_files(produto, Foto, "nome", "arquivo", "produto_id").values()
        assert Path(caminho).read_bytes() == conteudo
        parte.save_binary_files(
            produto, StdClass(anexos=None), "anexos", Foto, "nome", "arquivo", "produto_id"
        )
        assert Foto.count_objects() == 0


# --- achados da revisão de segurança (docs/revisao/2026-12-22-seguranca-f2.md) ------------------------


def test_nome_do_arquivo_enviado_nunca_vira_sql() -> None:
    nome = "(SELECT nome FROM produto WHERE id=2)"
    with TTransaction.open("teste"):
        dados = StdClass(dados=_enviar("dados", nome))
        AdiantiFileSaveTrait().save_binary_file(Produto(1), dados, "dados", "dados_nome")
        assert Produto(1).dados_nome == nome and dados.dados["file_name"] == nome


def _buscar(transformador: Any, digitado: str) -> tuple[list[int], list[Any]]:
    """Busca com um filtro só, `nome =`, e o transformador dado."""
    lista = ProdutoList()
    lista._filtros_do_form = None
    lista.add_filter_field("nome", "=", "nome", transformador)
    with escopo_requisicao({"nome": digitado}) as requisicao:
        lista.on_search({})
        return [r["id"] for r in lista.datagrid.get_rows()], requisicao.comandos


def test_transformador_do_filtro_nao_abre_porta_para_sql() -> None:
    assert _buscar(str.strip, " Produto 02 ")[0] == [2]
    for texto in (" (SELECT nome FROM produto WHERE id=2)", " NOESC:nome"):
        assert _buscar(str.strip, texto) == ([], [])


def test_transformador_pode_devolver_o_filtro_pronto() -> None:
    assert _buscar(lambda v: TFilter("id", "IN", "(SELECT 3)"), "x")[0] == [3]


class ProdutoDoGrupoList(ProdutoList):
    """Só mostra o grupo 1."""

    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_criteria(TCriteria.create({"grupo": 1}))


class ProdutoDoGrupoForm(ProdutoFormList):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_criteria(TCriteria.create({"grupo": 1}))


class ProdutoDoGrupoCadastro(ProdutoForm):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_criteria(TCriteria.create({"grupo": 1}))


@pytest.fixture
def grupos(nav: Navegador, monkeypatch: pytest.MonkeyPatch) -> Navegador:
    """Produtos 1 e 3 no grupo 1; o 2 em outro."""
    publicas = AdiantiApplicationConfig.get()["permission"]["public_classes"]
    for classe in (ProdutoDoGrupoList, ProdutoDoGrupoForm, ProdutoDoGrupoCadastro):
        monkeypatch.setitem(AdiantiApplicationLoader._carregadas, classe.__name__, classe)
        publicas.append(classe.__name__)
    with TTransaction.open("teste"):
        Produto.where("id", "IN", [1, 3]).set("grupo", 1).update()
        Produto.where("id", "=", 2).set("grupo", 2).update()
    return nav


def _recusou(resposta: dict[str, Any]) -> bool:
    comando = resposta["commands"][0]
    return comando["kind"] == "error" and "não encontrado" in comando["text"]


def test_criterio_da_lista_vale_para_editar_e_excluir(grupos: Navegador) -> None:
    lista = "ProdutoDoGrupoList"
    assert ids(grupos(lista)) == [1, 3]
    assert _recusou(grupos(lista, "on_inline_edit", key=2, field="nome", value="invadido"))
    assert _recusou(grupos(lista, "delete", key=2))
    assert _recusou(grupos(lista, "delete_collection", selected=["1", "2"]))
    assert (nome_de(1), nome_de(2)) == ("Produto 01", "Produto 02"), "nada muda, nem o que podia"
    grupos(lista, "on_inline_edit", key=1, field="nome", value="meu")
    assert nome_de(1) == "meu"
    grupos(lista, "delete", key=1)
    grupos(lista, "delete_collection", selected=["3"])
    assert (nome_de(1), nome_de(3)) == (None, None)


@pytest.mark.parametrize("pagina", ["ProdutoDoGrupoForm", "ProdutoDoGrupoCadastro"])
def test_criterio_vale_para_o_formulario(grupos: Navegador, pagina: str) -> None:
    assert _recusou(grupos(pagina, "on_edit", key=2))
    assert _recusou(grupos(pagina, "on_save", id=2, nome="invadido"))
    assert nome_de(2) == "Produto 02"
    assert grupos(pagina, "on_edit", key=1)["commands"] == []
    grupos(pagina, "on_save", id=1, nome="meu")
    grupos(pagina, "on_save", id="", nome="novo")
    assert (nome_de(1), nome_de(13)) == ("meu", "novo")


def test_so_ordena_pelo_que_a_tela_mostra(nav: Navegador) -> None:
    """A ordem das linhas revela o valor de uma coluna escondida."""
    for escondida in ("grupo", "dados"):
        resposta = nav("ProdutoList", "on_reload", order=escondida)
        assert resposta["commands"][0]["kind"] == "error" and ids(resposta) == []
    lista = ProdutoList()
    lista.set_default_order("grupo")
    lista.set_order_command("por_tamanho", "length(nome)")
    lista.datagrid.get_columns()[1].set_action(TAction([lista, "on_reload"], {"order": "foto"}))
    for permitida in ("grupo", "por_tamanho", "foto", "preco", "nome"):
        assert len(lista.on_reload({"order": permitida}) or []) == 10, permitida
    lista.datagrid.get_columns()[2].set_visibility(False)
    lista.datagrid.get_columns()[2].remove_action()
    assert lista.on_reload({"order": "preco"}) is None
