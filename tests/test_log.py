from pathlib import Path
from typing import Any
from xml.etree import ElementTree

import pytest

from nucleo.core.adianti_application_config import AdiantiApplicationConfig
from nucleo.log import TLoggerHTML, TLoggerSTD, TLoggerTPL, TLoggerTXT, TLoggerXML


def test_txt_limpa_o_arquivo_e_acrescenta(tmp_path: Path, relogio: Any) -> None:
    arquivo = tmp_path / "a.log"
    arquivo.write_text("velho")
    log = TLoggerTXT(arquivo)
    log.write("um")
    log.write("dois")
    assert arquivo.read_text() == "Debug: 2026-12-22 10:30:00 - um\nDebug: 2026-12-22 10:30:00 - dois\n"


def test_html_e_xml_escapam(tmp_path: Path) -> None:
    TLoggerHTML(tmp_path / "a.html").write("a < 5")
    assert "<i>a &lt; 5</i>" in (tmp_path / "a.html").read_text()
    TLoggerXML(tmp_path / "a.xml").write("a < 5")
    assert ElementTree.parse(tmp_path / "a.xml").findtext("message") == "a < 5"


def test_std(capsys: pytest.CaptureFixture[str], relogio: Any) -> None:
    TLoggerSTD().write("oi")
    assert capsys.readouterr().out == "Debug: 2026-12-22 10:30:00 - oi\n"


def test_tpl_vira_comando_dump_so_em_debug(requisicao: Any, relogio: Any) -> None:
    TLoggerTPL().write("SELECT 1")
    assert requisicao.comandos == [
        {"command": "dump", "title": None, "text": "SELECT 1", "time": "2026-12-22 10:30:00"}
    ]
    AdiantiApplicationConfig.load({"general": {"debug": "0"}})
    TLoggerTPL().write("SELECT 2")
    assert len(requisicao.comandos) == 1
