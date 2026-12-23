"""O mesmo exemplo dos dois lados: o Python gera, e o React desenha em tests/nucleo-react/do-python.test.tsx.

Mudou o JSON de propósito? Rode com NUCLEO_GRAVAR_EXEMPLO=1 e confira o teste do React.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from nucleo.control import TAction, TPage
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.json_contrato import para_json
from nucleo.util.std_class import StdClass
from nucleo.widget.chart import TBarChart, TLineChart, TNumericIndicator, TPieChart
from nucleo.widget.template import THtmlRenderer
from nucleo.widget.util import (
    TActionLink,
    TBarcodeDisplay,
    TBreadCrumb,
    TCalendar,
    TCardView,
    TDropDown,
    TExceptionView,
    TFullCalendar,
    TGantt,
    THyperLink,
    TIconView,
    TImage,
    TKanban,
    TMiniLoader,
    TPageStep,
    TPillBar,
    TProgressBar,
    TQRCodeDisplay,
    TSourceCode,
    TTextDisplay,
    TTimeline,
    TTreeView,
)

ARQUIVO = Path(__file__).parent / "nucleo-react/do-python.json"


class ExemploF4(TPage):
    def on_ver(self, param: Any) -> None: ...

    @staticmethod
    def on_mover(param: Any) -> None: ...


def _pecas() -> list[Any]:
    ver, mover = TAction([ExemploF4, "on_ver"]), TAction([ExemploF4, "on_mover"])
    cliente = StdClass(id=1, nome="Joana <i>Prates</i>", tipo="cliente", icone="fas:user", cor="#2b6cd0")

    migalhas, etapas, pilulas = TBreadCrumb.create(["Cadastros"]), TPageStep(), TPillBar()
    migalhas.add_item("Clientes", True)
    for peca in (etapas, pilulas):
        peca.add_item("Primeira", ver)
        peca.add_item("Segunda")
        peca.select("Segunda")
    barra = TProgressBar()
    barra.set_value(68)
    barra.set_label("Meta")
    menu = TDropDown("Exportar", "fas:download", True)
    menu.add_action("Em PDF", ver, "far:file-pdf red", "Baixa em PDF")
    codigo = TSourceCode()
    codigo.load_string("total = 1")
    mes = TCalendar()
    mes.set_year(2026)
    mes.set_month(12)
    mes.set_action(ver)

    linha = TTimeline()
    linha.add_item(
        1, "Aviso de {nome}", "Texto <b>forte</b>", "2026-12-22 14:20:00", "fas:check", None, cliente
    )
    linha.add_action(ver, "Ver aviso", "fas:eye")
    arvore = TTreeView()
    arvore.from_array({"Contratos": {"c1": "Contrato.pdf"}})
    cartoes = TCardView()
    cartoes.set_title_attribute("nome")
    cartoes.set_item_template("Pacote <b>Completo</b>")
    cartoes.set_color_attribute("cor")
    cartoes.add_action(ver, "Editar cartão", "far:edit")
    cartoes.add_item(cliente)
    icones = TIconView()
    icones.set_icon_attribute("icone")
    icones.set_label_attribute("tipo")
    icones.set_info_attributes(["id"])
    icones.add_context_menu_option("Abrir", ver)
    icones.enable_move_action(mover, {}, {"id": 2})
    icones.add_item(cliente)
    quadro = TKanban()
    quadro.add_stage(1, "Contato")
    quadro.add_item(10, 1, "Pedro", "Quer visita")
    quadro.add_item_action("Editar item", ver, "far:edit")
    quadro.add_stage_shortcut("Novo contato", ver, "fas:plus")
    quadro.set_item_drop_action(mover)
    agenda = TFullCalendar("2026-12-22")
    agenda.add_event(1, "Entrevista", "2026-12-22T08:00:00", "2026-12-22T09:00:00", None, "#1d7f50")
    agenda.set_event_update_action(mover)
    gantt = TGantt(TGantt.MODE_DAYS, "sm")
    gantt.set_title("Salas")
    gantt.set_start_date("2026-12-21")
    gantt.set_transformer_time_title(lambda inicio, fim, eventos: "21/12 a 04/01")
    gantt.add_row(1, "Sala 1")
    gantt.add_event(1, 1, "Pintura", "2026-12-22", "2026-12-24", None, 50)
    gantt.set_reload_action(ver)
    gantt.enable_drag_event(mover)

    barras, linhas, pizza, numero = TBarChart(), TLineChart(), TPieChart(), TNumericIndicator()
    for grafico in (barras, linhas):
        grafico.set_x_labels(["Nov", "Dez"])
        grafico.add_dataset("Novos", [3, 5])
    barras.set_title("Gráfico de barras")
    linhas.set_title("Gráfico de linhas")
    pizza.set_title("Gráfico de pizza")
    pizza.add_slice("Pix", 26)
    pizza.add_slice("Boleto", 6)
    numero.set_title("Receita")
    numero.set_number_prefix("R$")
    numero.set_value("48230.5")

    modelo = THtmlRenderer.create_from_string(
        "<h3>Olá, {$cliente->nome}</h3><ul><!--[visitas]--><li>{$dia}: {$acao}</li><!--[/visitas]--></ul>"
    )
    visitas = [{"dia": "Terça", "acao": TActionLink("Remarcar", ver)}, {"dia": "Quinta"}]
    modelo.enable_section("main", {"cliente": cliente, "visitas": visitas})

    return [
        TTextDisplay("Texto solto", "#2b6cd0", 14, "b"),
        TActionLink("Ver extrato", ver, icon="fas:receipt"),
        THyperLink("Site", "https://exemplo.com.br"),
        TImage("fas:user #ffffff #2b6cd0"),
        migalhas,
        etapas,
        pilulas,
        barra,
        TMiniLoader(),
        menu,
        TExceptionView(ValueError("Falha de exemplo")),
        mes,
        codigo,
        TQRCodeDisplay("https://exemplo.com.br"),
        TBarcodeDisplay("ABC-123"),
        *(linha, arvore, cartoes, icones, quadro, agenda, gantt, barras, linhas, pizza, numero, modelo),
    ]


def test_exemplo_e_o_mesmo_que_o_react_desenha(relogio: Any) -> None:
    AdiantiCoreApplication.set_action_verification(lambda classe, metodo: True)
    try:
        nos = para_json([peca.show() for peca in _pecas()])
    finally:
        AdiantiCoreApplication.set_action_verification(None)
    if os.environ.get("NUCLEO_GRAVAR_EXEMPLO"):
        ARQUIVO.write_text(json.dumps(nos, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
    assert nos == json.loads(ARQUIVO.read_text("utf-8"))
