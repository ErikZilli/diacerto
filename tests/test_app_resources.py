"""Modelos prontos de app/resources, gráficos a partir de tabela e documento para impressão."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from app.lib.util.ApplicationReport import ApplicationReport
from app.lib.util.GoogleChart import GoogleChart
from nucleo.core import NucleoError
from nucleo.widget.template import THtmlRenderer
from tests.apoio_app import APP, bancos, bancos_vazios
from tests.apoio_telas import Navegador, config_do_app, navegador, nos

RECURSOS = APP / "resources"
TABELA = [["Mês", "2025", "2026"], ["Jan", 10, 12.5], ["Fev", None, 7]]


def test_caixa_de_informacao_destaque_e_pagina_de_exemplo() -> None:
    caixa = THtmlRenderer.create(
        RECURSOS / "info-box.html",
        {"background": "blue", "icon": "users", "title": "Pessoas", "value": "<b>3</b>"},
    ).get_contents()
    assert 'class="info-box-icon bg-blue"' in caixa and 'class="fa fa-users"' in caixa
    assert "&lt;b&gt;3&lt;/b&gt;" in caixa
    destaque = THtmlRenderer.create(RECURSOS / "jumbotron.html", {"title": "Oi", "content": "Bom dia"})
    assert "<h1>Oi</h1><p>Bom dia</p>" in destaque.get_contents()
    pagina = THtmlRenderer.create(RECURSOS / "page_sample.html", {"exemplo": "assim"}).get_contents()
    assert "Variável entra como assim." in pagina and "<blockquote>" in pagina


def test_lista_com_e_sem_ver_mais() -> None:
    lista = THtmlRenderer(RECURSOS / "list_group.html")
    itens = [{"title": f"T{i}", "smallinfo": "ontem", "content": "c", "subcontent": "s"} for i in (1, 2)]
    lista.enable_section("main")
    lista.enable_section("items", itens, True)
    html = lista.get_contents()
    assert (
        html.count('class="list-group-item"') == 2 and "<h3>T2</h3>" in html and "list-group-mais" not in html
    )
    lista.enable_section("seemore", {"link": "/?class=SystemPostList", "caption": "Ver mais"})
    assert 'href="/?class=SystemPostList">Ver mais</a>' in lista.get_contents()


@pytest.mark.parametrize(
    ("tipo", "no"), [("bar", "TBarChart"), ("column", "TBarChart"), ("line", "TLineChart")]
)
def test_grafico_a_partir_da_tabela_do_google(tipo: str, no: str) -> None:
    renderizado = GoogleChart.create(tipo, TABELA, title="Vendas", ytitle="R$", height="300px").show()
    [grafico] = nos(renderizado, no)
    props = grafico["props"]
    assert (props["title"], props["height"], props["x_labels"]) == ("Vendas", 300, ["Jan", "Fev"])
    assert props["datasets"] == [{"name": "2025", "data": [10, None]}, {"name": "2026", "data": [12.5, 7]}]
    assert props.get("horizontal") == (True if tipo == "bar" else None)


def test_grafico_de_pizza_e_tabela_errada() -> None:
    [pizza] = nos(
        GoogleChart.create("pie", [["Plano", "Total"], ["Mensal", 3], ["Anual", 1]]).show(), "TPieChart"
    )
    assert pizza["props"]["slices"] == [{"name": "Mensal", "value": 3}, {"name": "Anual", "value": 1}]
    for tabela in ([], [["Só um"]], [["a", "b"], ["x"]]):
        with pytest.raises(NucleoError):
            GoogleChart.create("column", tabela)
    with pytest.raises(NucleoError):
        GoogleChart.create("radar", TABELA)


def test_relatorio_para_impressao(config_do_app: dict[str, Any]) -> None:
    modelo = THtmlRenderer.create_from_string(
        "<!--[main]--><table><tr><td>{{nome}}</td></tr></table><!--[/main]-->"
    )
    modelo.enable_section("main", {"nome": "<script>1</script>"})
    relatorio = ApplicationReport("Fatura <1>")
    relatorio.set_header("Estúdio & Cia")
    relatorio.set_footer("Página de teste")
    relatorio.add(modelo)
    relatorio.add("Texto {title} solto")
    relatorio.set_option("header_background", "#eeeeee")
    html = relatorio.get_contents()
    assert "<title>Fatura &lt;1&gt;</title>" in html
    assert "<header>Estúdio &amp; Cia</header><footer>Página de teste</footer>" in html
    assert "<td>&lt;script&gt;1&lt;/script&gt;</td>" in html and "Texto {title} solto" in html
    assert "background: #eeeeee" in html and "thead { display: table-header-group; }" in html
    arquivo = relatorio.save()
    assert arquivo.suffix == ".html" and arquivo.read_text("utf-8") == html
    for opcao, valor in (
        ("header_background", "red; } body { display:none"),
        ("nada", "1"),
        ("header_size", "x"),
    ):
        with pytest.raises(NucleoError):
            relatorio.set_option(opcao, valor)


def test_relatorio_sem_cabecalho_nao_deixa_espaco_vazio() -> None:
    html = ApplicationReport("Simples").get_contents()
    assert "<header>" not in html and "margin: 25px 25px 25px" in html


def test_boas_vindas_usa_o_destaque(navegador: Navegador, config_do_app: dict[str, Any]) -> None:
    config_do_app["general"]["welcome_message"] = "Bom <b>dia</b>"
    navegador.entrar()
    pagina = navegador("WelcomeView")["page"]
    [modelo] = nos(pagina, "THtmlRenderer")
    assert modelo["props"]["data"]["content"] == "Bom <b>dia</b>"
    assert "Administrador" in modelo["props"]["data"]["title"]


def test_todo_modelo_e_lido() -> None:
    for arquivo in Path(RECURSOS).glob("*.html"):
        if arquivo.name not in ("report.html",) and "<!--[main]-->" in arquivo.read_text("utf-8"):
            assert THtmlRenderer.create(arquivo, {}).show()["props"]["template"], arquivo.name
