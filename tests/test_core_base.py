import re
import threading
from pathlib import Path

import pytest

from nucleo.core._mensagens import MENSAGENS
from nucleo.core._mensagens_fr_de_it import FR_DE_IT
from nucleo.core.adianti_application_config import AdiantiApplicationConfig
from nucleo.core.adianti_core_translator import IDIOMAS, AdiantiCoreTranslator
from nucleo.core.contexto import escopo_requisicao, requisicao_atual
from nucleo.core.excecoes import NucleoError


def test_traduz_nos_tres_idiomas_com_parametro() -> None:
    chave = "The field ^1 is required"
    AdiantiCoreTranslator.set_language("en")
    assert AdiantiCoreTranslator.translate(chave, "Name") == "The field Name is required"
    AdiantiCoreTranslator.set_language("pt")
    assert AdiantiCoreTranslator.translate(chave, "Nome") == "O campo Nome é obrigatório"
    AdiantiCoreTranslator.set_language("es")
    assert "Nombre" in AdiantiCoreTranslator.translate(chave, "Nombre")
    assert AdiantiCoreTranslator.translate("nada disso") == "Message not found: nada disso"


def test_mensagens_completas_em_todos_os_idiomas() -> None:
    assert set(FR_DE_IT) == set(MENSAGENS) and all(map(all, FR_DE_IT.values()))
    ditas = set()
    for idioma in IDIOMAS:
        AdiantiCoreTranslator.set_language(idioma)
        ditas.add(AdiantiCoreTranslator.translate("Record saved"))
    assert len(ditas) == len(IDIOMAS) == 6
    parametros = {chave: re.findall(r"\^\d", chave) for chave in FR_DE_IT}
    for chave, textos in FR_DE_IT.items():
        assert all(set(re.findall(r"\^\d", t)) == set(parametros[chave]) for t in textos), chave


def test_idioma_desconhecido_e_ignorado() -> None:
    AdiantiCoreTranslator.set_language("en")
    AdiantiCoreTranslator.set_language("xx")
    assert AdiantiCoreTranslator.get_language() == "en"


@pytest.mark.parametrize(("navegador", "esperado"), [("es-AR,es;q=0.9", "es"), ("ja", "pt"), ("", "pt")])
def test_idioma_automatico(navegador: str, esperado: str) -> None:
    with escopo_requisicao(headers={"accept-language": navegador}):
        AdiantiCoreTranslator.set_language("auto,pt")
        assert AdiantiCoreTranslator.get_language() == esperado


def test_idioma_nao_vaza_entre_requisicoes() -> None:
    with escopo_requisicao():
        AdiantiCoreTranslator.set_language("es")
    assert AdiantiCoreTranslator.get_language() == "pt"


def test_requisicoes_em_threads_nao_se_misturam() -> None:
    vistos: dict[str, str] = {}
    barreira = threading.Barrier(2)

    def atender(nome: str) -> None:
        with escopo_requisicao({"quem": nome}):
            barreira.wait()
            vistos[nome] = requisicao_atual().params["quem"]

    threads = [threading.Thread(target=atender, args=(n,)) for n in ("a", "b")]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert vistos == {"a": "a", "b": "b"}


def test_config_le_toml_e_expande_ambiente(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    arquivo = tmp_path / "application.toml"
    arquivo.write_text(
        '[general]\napplication = "Meu App"\nlanguage = "pt"\ntimezone = "America/Sao_Paulo"\n'
        'debug = "0"\nseed = "${SEMENTE_TESTE}"\n',
        "utf-8",
    )
    monkeypatch.setenv("SEMENTE_TESTE", "abc")
    AdiantiApplicationConfig.start(arquivo)
    assert AdiantiApplicationConfig.get()["general"]["seed"] == "abc"
    assert AdiantiApplicationConfig.get_application_name() == "meuapp"
    assert AdiantiApplicationConfig.is_debug() is False
    monkeypatch.delenv("SEMENTE_TESTE")
    with pytest.raises(KeyError, match="SEMENTE_TESTE"):
        AdiantiApplicationConfig.start(arquivo)


def test_config_ausente(tmp_path: Path) -> None:
    with pytest.raises(NucleoError, match="Arquivo não encontrado"):
        AdiantiApplicationConfig.start(tmp_path / "nada.toml")
