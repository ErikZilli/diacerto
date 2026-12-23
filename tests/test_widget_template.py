"""THtmlRenderer: modelo vira nós permitidos, valores vão à parte e só como texto."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from nucleo.core.excecoes import NucleoError
from nucleo.util.std_class import StdClass
from nucleo.widget.base import TElement
from nucleo.widget.template import THtmlRenderer


def el(tag: str, *filhos: Any, **atributos: str) -> dict[str, Any]:
    no: dict[str, Any] = {"type": "TElement", "props": {"tag": tag, "attributes": atributos}}
    return {**no, "children": list(filhos)} if filhos else no


def secao(nome: str, *filhos: Any) -> dict[str, Any]:
    return {"type": "TSection", "props": {"name": nome}, "children": list(filhos)}


def props(html: str, valores: Any = None, **secoes: Any) -> dict[str, Any]:
    modelo = THtmlRenderer.create_from_string(html)
    modelo.enable_section("main", valores)
    for nome, valor in secoes.items():
        modelo.enable_section(nome, valor, isinstance(valor, list))
    no = modelo.show()
    assert no["type"] == "THtmlRenderer"
    return no["props"]


def test_json_do_contrato() -> None:
    html = """
    <!--[main]-->
    <h3>Olá, {$pessoa->nome}</h3>
    <!--[itens]-->
    <p>{{descricao}}: {$valor}</p>
    <!--[/itens]-->
    {$grade}
    <!--[/main]-->
    """
    pessoa = StdClass(nome="Joana", senha="segredo")
    itens = [{"descricao": "Visita", "valor": "R$ 59,90", "custo": 10}]
    assert props(html, {"pessoa": pessoa, "itens": itens, "grade": TElement.tag("b", "x"), "outro": 1}) == {
        "template": [
            el("h3", "Olá, {{pessoa.nome}}"),
            secao("itens", el("p", "{{descricao}}: {{valor}}")),
            "{{grade}}",
        ],
        "data": {"pessoa": {"nome": "Joana"}, "itens": [{"descricao": "Visita", "valor": "R$ 59,90"}]},
        "components": {"grade": el("b", "x")},
    }


def test_marcacao_perigosa_cai_no_servidor() -> None:
    html = """<div class="a" style="color:red;position:fixed" onclick="x()" data-id="7" id="caixa">
      <script>roubar()</script><style>p{}</style><iframe src="/x">y</iframe><font>oi</font>
      <a href="java&#09;script:x()">a</a><a href="/ok">b</a>
      <img src="data:image/svg+xml;base64,AAAA"><img src="data:image/png;base64,AAAA" alt="f">
    </div>"""
    caixa = props(html)["template"][0]
    assert caixa["id"] == "caixa"
    assert caixa["props"] == {
        "tag": "div",
        "attributes": {"class": "a", "style": "color: red", "data-id": "7"},
    }
    assert [f for f in caixa["children"] if f != " "] == [
        "oi ",
        el("a", "a"),
        el("a", "b", href="/ok"),
        el("img"),
        el("img", src="data:image/png;base64,AAAA", alt="f"),
    ]


def test_variavel_no_estilo_nao_passa() -> None:
    for estilo in ("color:{$x}", "color:{{x}}", "{$x}", "position:{$x};color:red"):
        saida = props(f'<p style="{estilo}">a</p>', {"x": "red;position:fixed"})
        assert saida["template"][0]["props"].get("attributes") in (None, {}, {"style": "color: red"})


def test_valor_nunca_vira_modelo_nem_marcacao() -> None:
    sujo = "<img src=x onerror=1> {{senha}} {$senha} number_format(1,2,',','.')"
    saida = props("<p title='{$nome|raw}'>{{nome}}</p>", {"nome": sujo, "senha": "123"})
    assert saida == {"template": [el("p", "{{nome}}", title="{{nome}}")], "data": {"nome": sujo}}


def test_tipos_viram_texto_e_nulo_fica_nulo() -> None:
    valores = {"a": Decimal("9.90"), "b": date(2026, 12, 22), "c": None, "d": True, "e": 2, "g": [1]}
    dados = props("{$a} {$b} {$c} {$d} {$e} {$f} {$g}", valores)["data"]
    assert dados == {"a": "9.90", "b": "2026-12-22", "c": None, "d": "1", "e": 2}


def test_secao_desligada_nao_sai_do_servidor() -> None:
    html = "<p>a</p><!--[admin]--><p>{$x}</p><!--[/admin]--><!--[aviso]--><p>{$x}</p><!--[/aviso]-->"
    saida = props(html, {"x": 1}, aviso={"x": 2})
    assert saida["template"] == [el("p", "a"), secao("aviso", el("p", "{{x}}"))]
    assert saida["data"] == {"aviso": {"x": 2}}
    assert props(html, {}, aviso=None)["data"] == {"aviso": True}


def test_main_desligada_mostra_so_as_secoes_ligadas() -> None:
    modelo = THtmlRenderer.create_from_string("<p>a</p><!--[um]-->b<!--[/um]--><!--[dois]-->c<!--[/dois]-->")
    modelo.enable_section("um")
    modelo.enable_section("dois")
    modelo.disable_section("dois")
    assert modelo.show()["props"] == {"template": [secao("um", "b")], "data": {"um": True}}


def test_secao_dentro_de_secao_e_componente_no_item() -> None:
    html = """<!--[pedidos]--><h4>{$numero} de {$loja}</h4>
    <!--[itens]--><p>Ver {$botao}</p><!--[/itens]--><!--[/pedidos]-->"""
    itens = [{"botao": TElement.tag("b", "1")}, {"botao": TElement.tag("b", "2")}]
    saida = props(html, {"loja": "Centro"}, pedidos=[{"numero": 7, "itens": itens}, {"numero": 8}])
    assert saida["template"] == [
        secao(
            "pedidos",
            el("h4", "{{numero}} de {{loja}}"),
            secao("itens", el("p", "Ver ", "{{botao}}")),
        )
    ]
    assert saida["data"] == {"loja": "Centro", "pedidos": [{"numero": 7, "itens": [{}, {}]}, {"numero": 8}]}
    assert saida["components"] == {
        "pedidos.0.itens.0.botao": el("b", "1"),
        "pedidos.0.itens.1.botao": el("b", "2"),
    }


def test_contas_e_formatos_sao_feitos_no_servidor() -> None:
    html = """<!--[itens]--><p>{$n}: number_format(evaluate({$q} * {$v}), 2, ',', '.')</p>
    {% set total += {$q} * {$v} %}<!--[/itens]--><b>number_format({$total}, 2, ',', '.')</b>
    <i>date_format({$dia}, 'd/m/Y')</i>"""
    itens = [{"n": "Visita", "q": 2, "v": Decimal("10.50")}, {"n": "Taxa", "q": 1, "v": 3}]
    modelo = THtmlRenderer.create_from_string(html)
    modelo.enable_section("main", {"dia": "2026-12-22"})
    modelo.enable_section("itens", itens, True)
    assert modelo.get_contents() == "<p>Visita: 21,00</p><p>Taxa: 3,00</p><b>24,00</b> <i>22/12/2026</i>"


def test_conteudo_em_html_escapa_os_valores() -> None:
    modelo = THtmlRenderer.create_from_string('<p title="{$n}">{$n}</p><a href="{$u}">x</a><br>')
    modelo.enable_section("main", {"n": '<b>"a"</b>', "u": "javascript:x()"})
    esperado = '<p title="&lt;b&gt;&quot;a&quot;&lt;/b&gt;">&lt;b&gt;&quot;a&quot;&lt;/b&gt;</p><a>x</a><br>'
    assert modelo.get_contents() == esperado


def test_lista_e_tabela_sem_fechar_as_marcas() -> None:
    assert props("<ul><li>a<li>b</ul><table><tr><td>1<td>2<tr><td>3</table>")["template"] == [
        el("ul", el("li", "a"), el("li", "b")),
        el("table", el("tr", el("td", "1"), el("td", "2")), el("tr", el("td", "3"))),
    ]


def test_secao_aberta_e_arquivo_que_nao_existe(tmp_path: Path) -> None:
    for html in ("<!--[a]--><p>x</p>", "<!--[a]--><!--[b]--><!--[/a]-->", "x<!--[/a]-->"):
        with pytest.raises(NucleoError):
            props(html)
    with pytest.raises(NucleoError):
        THtmlRenderer(tmp_path / "nao.html")
    arquivo = tmp_path / "sim.html"
    arquivo.write_text("<p>{$a}</p>", "utf-8")
    assert THtmlRenderer.create(arquivo, {"a": "ç"}).get_contents() == "<p>ç</p>"
