"""Item 1 de docs/revisao/2026-12-23-seguranca-reteste.md: tempo e memória da limpeza de HTML."""

from __future__ import annotations

import subprocess
import sys
from itertools import islice, product
from time import perf_counter

import pytest

from nucleo.core.excecoes import NucleoError
from nucleo.util import html_seguro
from nucleo.util.html_seguro import ECOMERCIAL, MARCAS, SAIDA, TAMANHO, limpar_html
from nucleo.widget.form import TField, THtmlEditor
from nucleo.widget.template.leitor import ler_html

# --- 1: tempo e memória da limpeza ------------------------------------------------------------------------

_MEDIR = """
import sys, threading, time
import psutil
from nucleo.util.html_seguro import SAIDA, limpar_html
n = 1600
abertas = lambda depois="": "".join(f'<b title="{i}">{depois}' for i in range(n))
paragrafos = "<p>x</p>" * n
casos = {
    "relatorio": lambda: "<p>" + abertas() + "</p>" + paragrafos,
    "fonte": lambda: "<p>" + abertas().replace("<b title", "<font size") + "</p>" + paragrafos,
    "atributo longo": lambda: '<p><b title="' + "y" * 50_000 + '"></p>' + paragrafos * 2,
    "fecha em comentario": lambda: "<p>" + abertas("<!--</b>-->") + "</p>" + paragrafos,
    "comentario curto": lambda: "<p>" + abertas("<!--></b>") + "</p>" + paragrafos,
    "comentario que acaba antes": lambda: abertas("<!-- --!><p></b>") + paragrafos,
    "espaco que nao e do HTML": lambda: "<p>" + abertas("</b\\v>") + "</p>" + paragrafos,
    "comentarios sem fim": lambda: "<!--" * 240_000,
    "fecha em outra celula": lambda: abertas("<table><td></b></table>") + paragrafos,
    "fecha em atributo": lambda: "<p>" + "".join(f'<b title={i}"</b>">' for i in range(n)) + paragrafos,
    "e comercial": lambda: "&" * 990_000,
    "e comercial com letra": lambda: "&a" * 490_000,
    "fechamentos": lambda: "</p>" * 240_000,
    "blocos": lambda: "<div>" * 9_900,
}
limpar_html("<p>x</p>")
html = casos[sys.argv[1]]()
processo = psutil.Process()
antes = pico = processo.memory_info().rss
fim = threading.Event()
def olhar():
    global pico
    while not fim.wait(0.002):
        pico = max(pico, processo.memory_info().rss)
vigia = threading.Thread(target=olhar)
vigia.start()
comeco = time.perf_counter()
saida = limpar_html(html)
tempo = time.perf_counter() - comeco
fim.set()
vigia.join()
info = processo.memory_info()
pico = max(pico, getattr(info, "peak_wset", 0))
assert len(saida) <= SAIDA
print(tempo, (pico - antes) / 2**20)
"""


@pytest.mark.parametrize(
    "caso",
    [
        "relatorio",
        "fonte",
        "atributo longo",
        "fecha em comentario",
        "comentario curto",
        "comentario que acaba antes",
        "espaco que nao e do HTML",
        "comentarios sem fim",
        "fecha em outra celula",
        "fecha em atributo",
        "e comercial",
        "e comercial com letra",
        "fechamentos",
        "blocos",
    ],
)
def test_1_html_pequeno_nao_gasta_memoria_nem_tempo(caso: str) -> None:
    """Em outro processo: o pico de memória é só dele. Antes, o caso do relatório pedia 771 MB."""
    feito = subprocess.run(
        [sys.executable, "-c", _MEDIR, caso], capture_output=True, text=True, timeout=60, check=False
    )
    assert feito.returncode == 0, feito.stderr
    tempo, memoria = map(float, feito.stdout.split())
    assert memoria < 60 and tempo < 2, (tempo, memoria)


def test_1_o_texto_fica_quando_a_formatacao_sai() -> None:
    limpo = limpar_html(
        "<p>" + "".join(f'<b title="{i}">' for i in range(1600)) + "</p>" + "<p>oi</p>" * 1600
    )
    assert limpo.count("oi") == 1600 and "<" not in limpo


def test_1_texto_comum_grande_continua_formatado() -> None:
    paragrafo = '<p>Um <b>dois <i>três</i></b> e <a href="/x" rel="noopener noreferrer">quatro</a></p>'
    assert limpar_html(paragrafo * 1500) == paragrafo * 1500
    colado = "<!--StartFragment-->" + "<p class=MsoNormal><b>oi</b> x</p>" * 200
    assert limpar_html(colado) == "<p><b>oi</b> x</p>" * 200


def test_1_imagem_embutida_grande_continua() -> None:
    imagem = f'<img src="data:image/png;base64,{"A" * 900_000}">'
    assert limpar_html(imagem) == imagem


def test_1_tamanho_maximo_de_entrada_e_de_saida(monkeypatch: pytest.MonkeyPatch) -> None:
    assert len(limpar_html("<p>x</p>" + "a" * TAMANHO)) <= SAIDA
    assert len(limpar_html("&" * (ECOMERCIAL + 1))) <= SAIDA
    assert "<" not in limpar_html("<br>" * (MARCAS + 1))
    monkeypatch.setattr(html_seguro, "SAIDA", 60)
    assert limpar_html("<p>" + "'" * 100 + "</p>") == " " + "&#x27;" * 9  # nunca corta no meio de um código


def test_1_o_editor_recusa_em_vez_de_cortar_calado(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(TField, "get_post_data", lambda campo: "a" * (TAMANHO + campo.sobra))
    campo = THtmlEditor("texto")
    campo.sobra = 1
    with pytest.raises(NucleoError, match="grande demais"):
        campo.get_post_data()
    campo.sobra = 0
    assert len(campo.get_post_data()) == TAMANHO


@pytest.mark.parametrize(
    "marca",
    [
        "<p {}>oi</p>",
        "<p {}",  # sem fechar
        "</p {}>oi",
        "<p x='>' {}>oi</p>",
        '<title><p a="</title><p {}>oi</p>',  # as aspas de dentro do título não valem
        "<!-- ' --><p {}>oi</p>",
        "<p/{}>oi</p>",
    ],
)
def test_2_marca_com_muitos_atributos_nao_prende_o_processador(marca: str) -> None:
    nomes = ("".join(letras) for letras in product("abcdefghijklmnopqrstuvwxyz", repeat=4))
    muitos = " ".join(islice(nomes, 197_000))
    inicio = perf_counter()
    limpo = limpar_html(marca.format(muitos))
    assert perf_counter() - inicio < 1 and "aaab=" not in limpo and "<" not in limpo


def test_2_atributos_em_muitas_marcas_e_marcas_dentro_de_aspas() -> None:
    casos = (
        "<p " + "a b c d e f g h i j " * 9 + ">",
        "<p a=\"<p b='",
        "<p/a=",
        "<p a=",
        '<p"',
    )
    for caso in casos:
        inicio = perf_counter()
        limpar_html((caso * 9_990)[:400_000] + "x" * 500_000)
        assert perf_counter() - inicio < 3, caso


def test_2_uso_comum_nao_perde_a_formatacao() -> None:
    word = "<p class=MsoNormal align=center style='margin:0;color:red' lang=PT-BR data-a=1><b>oi</b></p>"
    assert limpar_html(word * 1500) == '<p align="center" style="color: red"><b>oi</b></p>' * 1500
    assert limpar_html('<p title="' + "a b " * 5000 + '">oi</p>').startswith("<p title=")


def test_estilo_do_texto_fica_e_o_resto_sai() -> None:
    fica = (
        "color: rgb(200, 0, 0); background-color: #ff0; font-family: 'Courier New', monospace; "
        "font-size: 24px; line-height: 1.5; text-align: center"
    )
    assert limpar_html(f'<p style="{fica}">a</p>') == f'<p style="{fica}">a</p>'
    for ruim in (
        "position: fixed; inset: 0",
        "background: url(https://x.com/a.png)",
        "background-color: url(//x.com)",
        "color: var(--a)",
        "color: expression(alert(1))",
        "font-size: 1px",
        "font-size: 900px",
        "line-height: 0",
        "font-family: a) url(x",
        "color: red" + " " * 600,
        "color\\3a red",
    ):
        assert limpar_html(f'<p style="{ruim}">a</p>') == "<p>a</p>", ruim
    assert limpar_html('<p style="position:fixed;COLOR:Red">a</p>') == '<p style="color: Red">a</p>'


def test_estilo_do_texto_chega_a_quem_le() -> None:
    [no] = ler_html(limpar_html('<p style="color: red; top: 0">a</p>'))
    assert no["props"]["attributes"] == {"style": "color: red"}
