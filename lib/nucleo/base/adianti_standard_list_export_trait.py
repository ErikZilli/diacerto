"""Exporta a lista, com os filtros da busca, para CSV, Excel, XML e PDF.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import csv
import re
import xml.etree.ElementTree as ET
from collections.abc import Callable, Iterator
from decimal import Decimal
from pathlib import Path
from typing import Any

from nucleo.control.tpage import TPage
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.arquivos import novo_arquivo_de_saida
from nucleo.core.contexto import requisicao_atual
from nucleo.core.excecoes import NucleoError
from nucleo.core.permissao import exige_permissao_de
from nucleo.database import TTransaction
from nucleo.util.std_class import to_text
from nucleo.widget.base.telement import texto_do_no

_INVALIDOS_NO_XML = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")
_FORMULA = ("=", "+", "-", "@", "\t", "\r")


class AdiantiStandardListExportTrait:
    datagrid: Any
    database: Any
    active_record: Any
    _limit: int | None
    on_reload: Callable[..., Any]

    @exige_permissao_de("on_reload")
    def on_export_csv(self, param: Any = None) -> None:
        self._exportar("csv", self.export_to_csv, param)

    @exige_permissao_de("on_reload")
    def on_export_xls(self, param: Any = None) -> None:
        """Gera .xlsx, o formato atual do Excel."""
        self._exportar("xlsx", self.export_to_xls, param)

    @exige_permissao_de("on_reload")
    def on_export_xml(self, param: Any = None) -> None:
        self._exportar("xml", self.export_to_xml, param)

    @exige_permissao_de("on_reload")
    def on_export_pdf(self, param: Any = None) -> None:
        self._exportar("pdf", self.export_to_pdf, param)

    def _exportar(self, extensao: str, gerar: Callable[[Path], None], param: Any) -> None:
        limite = self._limit
        try:
            destino = novo_arquivo_de_saida(extensao)
            gerar(destino)
            TPage.open_file(destino, f"{self.active_record.__name__}.{extensao}")
        except Exception as erro:
            AdiantiCoreApplication.mostrar_erro(erro)
        finally:
            self._limit = limite
        if not requisicao_atual().params.get("static"):
            self.on_reload(param)  # a tela volta a mostrar só uma página

    def _carregar_tudo(self) -> list[Any]:
        self._limit = 0
        objetos = self.on_reload({})
        if objetos is None:
            raise NucleoError("A lista não carregou")
        return objetos

    def _colunas(self) -> list[Any]:
        return [coluna for coluna in self.datagrid.get_columns() if coluna.is_printable()]

    def _linhas(self) -> Iterator[list[Any]]:
        """Valores das colunas que podem ser impressas, sem os transformadores da tela."""
        objetos = self._carregar_tudo()
        colunas = [coluna.get_name() for coluna in self._colunas()]
        with TTransaction.open_fake(self.database):  # a coluna pode ler relação do banco
            for objeto in objetos:
                yield [self.datagrid.get_column_content(objeto, nome) for nome in colunas]

    def _titulos(self) -> list[str]:
        return [coluna.get_label() for coluna in self._colunas()]

    def export_to_csv(self, output: Path) -> None:
        with output.open("w", encoding="utf-8-sig", newline="") as arquivo:  # com BOM o Excel acerta o acento
            escritor = csv.writer(arquivo, lineterminator="\n")
            escritor.writerow(self._titulos())
            escritor.writerows([_sem_formula(valor) for valor in linha] for linha in self._linhas())

    def export_to_xls(self, output: Path) -> None:
        from openpyxl import Workbook
        from openpyxl.cell import WriteOnlyCell
        from openpyxl.styles import Font, PatternFill
        from openpyxl.utils import get_column_letter

        livro = Workbook(write_only=True)
        folha = livro.create_sheet("Dados")
        for indice, coluna in enumerate(self._colunas(), 1):
            folha.column_dimensions[get_column_letter(indice)].width = _largura(coluna.get_width()) / 7

        def celula(valor: Any) -> Any:
            if isinstance(valor, int | float | Decimal) and not isinstance(valor, bool):
                return WriteOnlyCell(folha, valor)  # pyright: ignore[reportArgumentType]  # aceita Decimal
            nova = WriteOnlyCell(folha, _INVALIDOS_NO_XML.sub("", to_text(valor)))
            nova.data_type = "s"  # texto que começa com = não vira fórmula
            return nova

        titulos = [celula(titulo) for titulo in self._titulos()]
        for titulo in titulos:
            titulo.font = Font(bold=True, color="FFFFFF")
            titulo.fill = PatternFill("solid", fgColor="617FC3")
        folha.append(titulos)
        for linha in self._linhas():
            folha.append([celula(valor) for valor in linha])
        livro.save(output)

    def export_to_xml(self, output: Path) -> None:
        raiz = ET.Element("dataset")
        nomes = [_nome_xml(coluna.get_name()) for coluna in self._colunas()]
        for linha in self._linhas():
            registro = ET.SubElement(raiz, self.active_record.__name__)
            for nome, valor in zip(nomes, linha, strict=True):
                ET.SubElement(registro, nome).text = _INVALIDOS_NO_XML.sub("", to_text(valor))
        ET.indent(raiz)
        ET.ElementTree(raiz).write(output, encoding="utf-8", xml_declaration=True)

    def export_to_pdf(self, output: Path) -> None:
        """Usa os transformadores da tela, como a impressão da origem."""
        from xml.sax.saxutils import escape

        from reportlab.lib import colors, pagesizes
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, TableStyle

        self.datagrid.prepare_for_printing()
        self._carregar_tudo()
        colunas = self._colunas()
        estilo = getSampleStyleSheet()["BodyText"]
        estilo.fontSize, estilo.leading = 8, 10

        def paragrafo(valor: Any) -> Paragraph:
            return Paragraph(escape(texto_do_no(valor)), estilo)

        folha = getattr(pagesizes, str(self.datagrid.get_page_size()).upper(), pagesizes.A4)
        if self.datagrid.get_page_orientation() == "landscape":
            folha = pagesizes.landscape(folha)
        documento = SimpleDocTemplate(
            str(output), pagesize=folha, leftMargin=28, rightMargin=28, topMargin=28, bottomMargin=28
        )
        larguras = [_largura(coluna.get_width()) for coluna in colunas]
        escala = documento.width / sum(larguras)
        dados: list[list[Any]] = [
            [Paragraph(f"<b>{escape(titulo)}</b>", estilo) for titulo in self._titulos()]
        ]
        linhas = self.datagrid.get_rows()
        rodape = self.datagrid.get_footer()
        faixas = []
        for linha in [*linhas, {"cells": rodape}] if rodape else linhas:
            if linha.get("kind") == "group":
                faixas.append(("SPAN", (0, len(dados)), (-1, len(dados))))
                dados.append(
                    [Paragraph(f"<b>{escape(linha['label'])}</b>", estilo)] + [""] * (len(colunas) - 1)
                )
                continue
            dados.append([paragrafo(linha["cells"].get(coluna.get_name())) for coluna in colunas])
        tabela = LongTable(dados, colWidths=[largura * escala for largura in larguras], repeatRows=1)
        tabela.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8ECF4")),
                    ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.HexColor("#C8CEDA")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    *faixas,
                ]
            )
        )
        documento.build([tabela])


def _sem_formula(valor: Any) -> Any:
    """Texto que o Excel leria como fórmula ganha um apóstrofo. Número negativo fica como está."""
    if isinstance(valor, str) and valor.startswith(_FORMULA) and not re.fullmatch(r"-?[\d.,]+", valor):
        return f"'{valor}"
    return to_text(valor)


def _largura(largura: Any) -> float:
    """Largura em pixels. Porcentagem conta 5 px por ponto e a ausente vale 100, como na origem."""
    if isinstance(largura, str) and largura.endswith("%"):
        return max(float(largura[:-1]) * 5, 10)
    try:
        return max(float(largura), 10)
    except (TypeError, ValueError):
        return 100


def _nome_xml(nome: str) -> str:
    limpo = re.sub(r"\W+", "_", nome.replace("->", "_").strip("{}() "))
    return limpo if re.match(r"[^\W\d]", limpo) else f"_{limpo}"
