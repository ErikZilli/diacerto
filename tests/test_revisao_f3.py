"""Reproduz os achados de docs/revisao/2026-12-22-seguranca-f3.md. O número no nome é o do achado."""

from __future__ import annotations

import base64
import io
import logging
import os
from pathlib import Path
from typing import Any

import pytest

from nucleo.base import AdiantiFileSaveTrait, TStandardForm
from nucleo.core import AdiantiApplicationConfig, AdiantiApplicationLoader
from nucleo.core.arquivos import (
    arquivo_para_baixar,
    assinar_envio,
    guardar_envio,
    novo_arquivo_de_saida,
    url_de_download,
)
from nucleo.core.assinatura import assinar
from nucleo.core.contexto import escopo_requisicao, requisicao_atual
from nucleo.core.excecoes import NucleoError, ValidacaoError
from nucleo.database import TCriteria, TFilter, TRecord, TTransaction
from nucleo.registry import TSession
from nucleo.service import AdiantiMultiSearchService
from nucleo.util.adianti_template_handler import AdiantiTemplateHandler
from nucleo.util.std_class import StdClass
from nucleo.validator import TRequiredValidator
from nucleo.widget.form import TEntry, TFieldList, TFile, TForm, TMultiFile
from nucleo.widget.wrapper import (
    TDBArrowStep,
    TDBCheckGroup,
    TDBCombo,
    TDBEntry,
    TDBMultiCombo,
    TDBMultiSearch,
    TDBRadioGroup,
    TDBSeekButton,
    TDBSelect,
    TDBSortList,
    TDBUniqueSearch,
)
from nucleo.wrapper import BootstrapFormBuilder


class Ficha(TRecord):
    TABLENAME = "ficha"
    PRIMARYKEY = "id"
    IDPOLICY = "max"

    def apelido(self) -> str:
        return str(self.nome)


@pytest.fixture(autouse=True)
def preparo(banco: Any, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setitem(AdiantiApplicationLoader._carregadas, "Ficha", Ficha)
    monkeypatch.chdir(tmp_path)
    AdiantiApplicationConfig.load({"general": {"application": "teste", "seed": "s" * 32}})
    with TTransaction.open("teste") as conn:
        conn.query(
            "CREATE TABLE ficha (id integer primary key, nome varchar(80), custo integer, unidade integer,"
            " arquivo text, dados text, dados_nome varchar(80))"
        )
        for i, unidade in ((1, 1), (2, 2), (3, 1)):
            Ficha.create({"id": i, "nome": f"Ficha {i}", "custo": i * 10, "unidade": unidade})


def _enviado(campo: str = "arquivo", nome: str = "a.pdf") -> dict[str, str]:
    return guardar_envio(io.BytesIO(b"conteudo"), nome, campo, assinar_envio(campo))


def _anexar(id_: int = 1, nome: str = "a.pdf") -> str:
    with TTransaction.open("teste"):
        ficha = Ficha(id_)
        AdiantiFileSaveTrait().save_file(
            ficha, StdClass(arquivo=_enviado(nome=nome)), "arquivo", "files/fichas"
        )
        return str(Ficha(id_).arquivo)


def _valor(caminho: Any) -> Any:
    campo = TFile("arquivo")
    campo.set_value(caminho)
    return campo.get_value()


# --- 1 -----------------------------------------------------------------------------------------------


def test_1_anexo_enviado_pode_ser_baixado() -> None:
    caminho = _anexar()
    valor = _valor(caminho)
    assert valor["file_name"] == "a.pdf"
    arquivo, nome = arquivo_para_baixar(valor["url"].partition("signed=")[2])
    assert (arquivo.read_bytes(), nome) == (b"conteudo", "a.pdf")
    varios = TMultiFile("arquivos")
    varios.set_value({7: caminho, 8: "../segredo.env"})
    assert ["url" in item for item in varios.get_value()] == [True, False]


def test_1_caminho_do_anexo_nao_da_para_adivinhar() -> None:
    um, outro = _anexar(1), _anexar(3)
    assert Path(um).name != Path(outro).name and not Path("files/fichas/1/a.pdf").exists()


def test_1_caminho_de_fora_nao_gera_endereco(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    segredo = tmp_path / "segredo.env"
    segredo.write_text("seed=x")
    _anexar()
    solto = tmp_path / "files/fichas/solto.txt"  # na pasta certa, mas não veio pelo envio
    solto.write_text("x")
    ruins = [segredo, "segredo.env", "files/../segredo.env", "files/fichas/../../segredo.env", solto]
    ruins += ["files", "files/.registro", "\0", "//servidor/pasta/x", "C:x", "x" * 5000]
    registro = next((tmp_path / "files/.registro").iterdir())
    with caplog.at_level(logging.WARNING, "nucleo.engine"):
        for ruim in (*ruins, registro):
            valor = _valor(str(ruim))
            assert valor and "url" not in valor, ruim
    assert len(caplog.records) == len(ruins) + 1


def test_1_link_simbolico_para_fora(tmp_path: Path) -> None:
    caminho, segredo = Path(_anexar()), tmp_path / "segredo.env"
    segredo.write_text("seed=x")
    endereco = _valor(str(caminho))["url"].partition("signed=")[2]
    caminho.unlink()
    if os.name == "nt":  # junção de pasta não pede administrador
        import _winapi

        caminho.parent.rmdir()
        segredo.rename(tmp_path / caminho.name)
        _winapi.CreateJunction(str(tmp_path), str(caminho.parent))
    else:
        caminho.symlink_to(segredo)
    assert caminho.is_file()
    assert "url" not in _valor(str(caminho))
    with pytest.raises(NucleoError):
        arquivo_para_baixar(endereco)


def test_1_download_confere_a_pasta_de_novo(tmp_path: Path) -> None:
    segredo = tmp_path / "segredo.env"
    segredo.write_text("seed=x")
    with pytest.raises(NucleoError):
        url_de_download(segredo)
    for dados in ({"path": str(segredo)}, {"dir": "anexos", "file": "../segredo.env"}, {"dir": "x"}, {}):
        assinado = assinar({"name": "x", **dados}, "AdiantiDownload", validade=60)
        with pytest.raises(NucleoError):
            arquivo_para_baixar(assinado)


def test_1_pastas_de_download_da_configuracao(tmp_path: Path) -> None:
    manual = tmp_path / "manuais/uso.pdf"
    manual.parent.mkdir()
    manual.write_bytes(b"x")
    AdiantiApplicationConfig.load({"general": {"seed": "s" * 32}, "files": {"download_dirs": ["manuais"]}})
    assert arquivo_para_baixar(url_de_download(manual).partition("signed=")[2])[0].samefile(manual)
    saida = novo_arquivo_de_saida("csv")
    saida.write_text("a")
    assert arquivo_para_baixar(url_de_download(saida, "x.csv").partition("signed=")[2])[1] == "x.csv"


def test_1_salvar_fora_da_pasta_de_anexos_e_recusado() -> None:
    with TTransaction.open("teste"), pytest.raises(NucleoError, match="attachments_dir"):
        dados = StdClass(arquivo=_enviado())
        AdiantiFileSaveTrait().save_file(Ficha(1), dados, "arquivo", "outra/pasta")


def test_1_arquivo_guardado_no_banco_tambem_baixa() -> None:
    parte = AdiantiFileSaveTrait()
    with TTransaction.open("teste"):
        dados = StdClass(dados=_enviado("dados", "x.bin"))
        parte.save_binary_file(Ficha(1), dados, "dados", "dados_nome")
        caminho = parte.load_binary_file(Ficha(1), "dados", "dados_nome")
        assert caminho == parte.load_binary_file(Ficha(1), "dados", "dados_nome"), "não acumula cópias"
    valor = _valor(caminho)
    assert valor["file_name"] == "x.bin" and "url" in valor


def test_1_anexo_apagado_sai_do_registro(tmp_path: Path) -> None:
    caminho = _anexar()
    with TTransaction.open("teste"):
        AdiantiFileSaveTrait().save_file(Ficha(1), StdClass(arquivo=None), "arquivo", "files/fichas")
    Path(caminho).write_text("outro arquivo no mesmo lugar")
    assert "url" not in _valor(caminho) and list((tmp_path / "files/.registro").iterdir()) == []


# --- 3 -----------------------------------------------------------------------------------------------


def _da_unidade_1() -> TCriteria:
    return TCriteria.create({"unidade": 1})


def _campos_do_banco() -> list[Any]:
    fixos = ("teste", Ficha, "id", "nome", "id")
    um: list[Any] = [TDBCombo, TDBRadioGroup, TDBArrowStep, TDBUniqueSearch]
    varios: list[Any] = [TDBSelect, TDBMultiCombo, TDBCheckGroup, TDBSortList, TDBMultiSearch]
    return [
        *(classe("ficha", *fixos, _da_unidade_1()) for classe in um),
        TDBSeekButton("ficha", "teste", "form", Ficha, "nome", criteria=_da_unidade_1()),
        *(classe("ficha", *fixos, _da_unidade_1()) for classe in varios),
    ]


def _validar(campo: Any, enviado: Any) -> Any:
    form = TForm("form")
    form.add_field(campo)
    requisicao_atual().params["ficha"] = enviado
    form.validate()
    return form.get_data().ficha


def test_3_chave_fora_do_criterio_e_recusada() -> None:
    for posicao, campo in enumerate(_campos_do_banco()):
        assert _validar(campo, "3") in ("3", ["3"]), campo
        for vazio in ("", None, []):
            _validar(campo, vazio)
        campo.set_label("Ficha")
        for ruim in ("2", "99", "x", *([["1", "2"]] if posicao > 4 else [])):
            with pytest.raises(ValidacaoError, match="Ficha") as erro:
                _validar(campo, ruim)
            assert list(erro.value.campos) == ["ficha"]
        try:
            assert _validar(campo, {"a": "3"}) in ("", None, []), "objeto no lugar da chave: recusa ou vazio"
        except ValidacaoError:
            pass
        campo.disable_key_validation()
        _validar(campo, "2")


def test_3_na_lista_de_campos_e_com_separador() -> None:
    form, _ = _lista(TDBUniqueSearch("ficha", "teste", Ficha, "id", "nome", None, _da_unidade_1()))
    requisicao_atual().params["itens"] = [{"ficha": "1"}, {"ficha": "2"}]
    with pytest.raises(ValidacaoError) as erro:
        form.validate()
    assert list(erro.value.campos) == ["itens.1.ficha"]
    varios = TDBMultiSearch("ficha", "teste", Ficha, "id", "nome", None, _da_unidade_1())
    varios.set_value_separator(",")
    assert _validar(varios, ["1", "3"]) == "1,3"
    with pytest.raises(ValidacaoError):
        _validar(varios, ["1", "2"])


def test_3_item_que_veio_da_lista_ligada_vale() -> None:
    form = TForm("form")
    de = TDBSortList("de", "teste", Ficha, "id", "nome", None, _da_unidade_1())
    para = TDBSortList("para", "teste", Ficha, "id", "nome", None, TCriteria.create({"unidade": 2}))
    de.connect_to(para)
    form.set_fields([de, para])
    requisicao_atual().params.update({"de": ["1"], "para": ["2", "3"]})
    form.validate()
    assert (para.show() or {})["props"]["value"] == ["2", "3"]


def test_3_texto_com_sugestoes_continua_livre() -> None:
    assert _validar(TDBEntry("ficha", "teste", Ficha, "nome"), "outro nome") == "outro nome"


# --- 4 -----------------------------------------------------------------------------------------------


class FichaForm(TStandardForm):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_database("teste")
        self.set_active_record("Ficha")
        self.form = BootstrapFormBuilder("ficha")
        id_, self.nome, self.custo, unidade = (TEntry(n) for n in ("id", "nome", "custo", "unidade"))
        self.custo.add_validation("Custo", TRequiredValidator())
        unidade.set_value(9)
        for campo in (id_, self.custo, unidade):
            campo.set_editable(False)
        self.form.add_fields([id_], [self.nome], [self.custo], [unidade])


def _gravar(**dados: Any) -> FichaForm:
    requisicao_atual().params.clear()
    requisicao_atual().params.update(dados)
    pagina = FichaForm()
    pagina.on_save(dados)
    return pagina


def _ler(id_: int) -> tuple[Any, ...]:
    with TTransaction.open("teste"):
        ficha = Ficha(id_)
        return ficha.nome, ficha.custo, ficha.unidade


def test_4_campo_travado_mantem_o_valor_do_banco() -> None:
    _gravar(id="1", nome="Nova", custo="1", unidade="2")
    assert _ler(1) == ("Nova", 10, 1), "a chave travada ainda diz qual é o registro"
    _gravar(id="", nome="Quarta", custo="1", unidade="2")
    assert _ler(4) == ("Quarta", None, 9), "registro novo leva o que a página pôs, nunca o que veio"


def test_4_objeto_simples_e_opcao_de_aceitar() -> None:
    requisicao_atual().params.update({"id": "1", "nome": "x", "custo": "1", "unidade": "2"})
    pagina = FichaForm()
    assert vars(pagina.form.get_data()) == {"id": "1", "nome": "x"}
    pagina.custo.enable_post_when_locked()
    assert pagina.form.get_data().custo == "1"


def test_4_tela_que_volta_mostra_o_campo_travado() -> None:
    requisicao_atual().params.update({"id": "1", "nome": "x", "custo": "30", "unidade": "1"})
    form = FichaForm().form
    form.set_data(form.get_data())
    assert form.get_field("custo").get_value() is None, "o programa não recebe o valor do navegador"
    form.show()
    assert [form.get_field(n).get_value() for n in ("custo", "unidade")] == ["30", "1"]


# --- 5 -----------------------------------------------------------------------------------------------


def _lista(*campos: Any) -> tuple[TForm, TFieldList]:
    form, lista = TForm("form"), TFieldList("itens")
    for campo in campos:
        lista.add_field(campo.get_name(), campo)
    form.add_field(lista)
    return form, lista


def test_5_lista_de_campos_tem_limite_de_linhas() -> None:
    form, lista = _lista(TEntry("nome"))
    with escopo_requisicao({"itens": [{"nome": "x"}] * 501}):
        for ler in (form.get_data, form.validate, lista.get_row_count):
            with pytest.raises(NucleoError, match="500"):
                ler()
        lista.set_max_rows(501)
        assert len(form.get_data().itens) == 501


def test_5_busca_na_lista_faz_uma_consulta_por_coluna(monkeypatch: pytest.MonkeyPatch) -> None:
    from nucleo.database import TRepository

    consultas = []
    original = TRepository.load
    monkeypatch.setattr(
        TRepository, "load", lambda self, *a, **k: consultas.append(1) or original(self, *a, **k)
    )
    form, lista = _lista(TDBUniqueSearch("ficha", "teste", Ficha, "id", "nome"))
    enviadas = [{"ficha": str(1 + i % 4)} for i in range(200)]
    with escopo_requisicao({"itens": enviadas}):
        form.set_data(form.get_data())
        props = (lista.show() or {})["props"]
    assert len(props["rows"]) == 200 and len(consultas) == 1
    assert dict(props["fields"][0]["field"]["props"]["items"]) == {str(i): f"Ficha {i}" for i in (1, 2, 3)}


# --- 6 -----------------------------------------------------------------------------------------------


def test_6_texto_do_registro_nunca_e_lido_como_modelo() -> None:
    with TTransaction.open("teste"):
        ficha = Ficha(1)
        ficha.nome = "x {custo} {apelido()}"
        ficha.store()
        for modelo in ("{apelido()}", "{nome}"):
            assert AdiantiTemplateHandler.replace(modelo, ficha, None, True) == ficha.nome
        misturado = "{apelido()}|{custo}|{nada()}|{% set x = {apelido()} %}"
        esperado = f"{ficha.nome}|10|{{nada()}}|{{% set x = {ficha.nome} %}}"
        assert AdiantiTemplateHandler.replace(misturado, ficha, None, True) == esperado


def test_6_mascara_com_metodo_vale_no_campo_preenchido() -> None:
    campo = TDBUniqueSearch("ficha", "teste", Ficha, "id", "nome")
    campo.set_mask("{apelido()} ({unidade})")
    campo.set_value(2)
    assert (campo.show() or {})["props"]["items"] == [["2", "Ficha 2 (2)"]]


# --- 7 -----------------------------------------------------------------------------------------------


def test_7_endereco_nao_mostra_o_caminho(tmp_path: Path) -> None:
    caminho = _anexar()
    corpo = _valor(caminho)["url"].partition("signed=")[2].split(".")[0]
    texto = base64.urlsafe_b64decode(corpo + "=" * (-len(corpo) % 4)).decode()
    assert "a.pdf" in texto
    for segredo in ("files", "fichas", Path(caminho).name, tmp_path.name):
        assert segredo not in texto


def test_7_trocar_a_chave_do_servidor_nao_desliga_os_anexos() -> None:
    caminho = _anexar()
    AdiantiApplicationConfig.load({"general": {"application": "teste", "seed": "z" * 32}})
    assert "url" in _valor(caminho)


# --- 8 -----------------------------------------------------------------------------------------------


def test_8_csrf_do_formulario_de_dentro_vale_para_o_de_fora() -> None:
    fora, meio, dentro = (BootstrapFormBuilder(nome) for nome in ("fora", "meio", "dentro"))
    meio.add_content([dentro])
    fora.add_content([meio])
    fora.validate()
    dentro.enable_csrf_protection()  # depois de montado também vale
    for formulario in (fora, dentro):
        with pytest.raises(NucleoError):
            formulario.validate()
    desenho = str(fora.show())
    codigo = TSession.get_value("csrf_token_fora")
    assert codigo and desenho.count("'csrf_token'") == 1 and codigo in desenho
    requisicao_atual().params["csrf_token"] = codigo
    fora.validate()
    dentro.validate()


# --- 10 ----------------------------------------------------------------------------------------------


def test_10_codigo_de_arquivo_inventado_e_recusado() -> None:
    parte, inventado = AdiantiFileSaveTrait(), {"file_id": "inventado", "file_name": "x"}
    pasta = "files/fichas"
    with TTransaction.open("teste"):
        for ruim in (inventado, {"file_name": "x"}):
            for gravar in (
                lambda v: parte.save_file(Ficha(1), StdClass(arquivo=v), "arquivo", "files/fichas"),
                lambda v: parte.save_binary_file(Ficha(1), StdClass(dados=v), "dados", "dados_nome"),
                lambda v: parte.save_files(
                    Ficha(9), StdClass(lista=[v]), "lista", pasta, Ficha, "arquivo", "unidade"
                ),
                lambda v: parte.save_files_by_comma(
                    Ficha(1), StdClass(arquivo=[v]), "arquivo", "files/fichas"
                ),
            ):
                with pytest.raises(NucleoError):
                    gravar(ruim)
    caminho = _anexar()
    with TTransaction.open("teste"), pytest.raises(NucleoError):
        parte.save_file(Ficha(1), StdClass(arquivo=inventado), "arquivo", "files/fichas")
    mesmo = {"file_id": _valor(caminho)["file_id"]}
    with TTransaction.open("teste"):
        parte.save_file(Ficha(1), StdClass(arquivo=mesmo), "arquivo", "files/fichas")
        assert Ficha(1).arquivo == caminho


# --- 11 ----------------------------------------------------------------------------------------------


def _buscar(valor: Any, minimo: int = 3) -> list[Any]:
    assinado = AdiantiMultiSearchService.assinar("teste", Ficha, "id", "nome", min_length=minimo)
    return [rotulo for _, rotulo in AdiantiMultiSearchService.on_search({"signed": assinado, "value": valor})]


def test_11_busca_tem_limite_de_chaves_e_minimo_de_letras() -> None:
    with pytest.raises(NucleoError):
        _buscar([str(i) for i in range(1001)])
    assert len(_buscar([str(i) for i in range(1000)])) == 3
    assert _buscar("Fi") == [] and len(_buscar("Fic")) == 3
    assert _buscar("", 1) == [] and len(_buscar("", 0)) == 3


def test_11_porcento_e_sublinhado_sao_texto_comum() -> None:
    with TTransaction.open("teste"):
        Ficha.create({"id": 7, "nome": "Meta 100% da_casa!"})
    assert _buscar("%", 1) == _buscar("_", 1) == _buscar("!", 1) == ["Meta 100% da_casa!"]
    assert _buscar("%%%") == [] and _buscar("meta casa") == ["Meta 100% da_casa!"]
    assert _buscar("0% da_") == ["Meta 100% da_casa!"]


def test_11_filtro_com_escape_sobrevive_a_assinatura() -> None:
    filtro = TFilter("nome", "like", "%!%%", literal=True, escape="!")
    assert TFilter.from_dict(filtro.to_dict()).dump() == filtro.dump() == "nome like '%!%%' ESCAPE '!'"
    for ruim in ("'", "ab", "", "\\"):
        with pytest.raises(ValueError):
            TFilter("nome", "like", "x", escape=ruim)


def test_11_campo_com_chaves_demais_nao_quebra_o_banco() -> None:
    campo = TDBMultiSearch("ficha", "teste", Ficha, "id", "nome")
    campo.set_value([str(i) for i in range(1, 40_000)])
    assert len((campo.show() or {})["props"]["items"]) == 3
