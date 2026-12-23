"""JSON dos campos, conforme as seções 4 e 11 de docs/framework/contrato-json.md."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, time
from decimal import Decimal
from typing import Any

import pytest

from nucleo.control import TAction, TPage
from nucleo.core import AdiantiApplicationConfig, AdiantiApplicationLoader
from nucleo.core.contexto import escopo_requisicao
from nucleo.core.excecoes import NucleoError, ValidacaoError
from nucleo.validator import TEmailValidator, TMaxLengthValidator, TMinLengthValidator
from nucleo.widget.form import (
    AdiantiFormInterface,
    AdiantiWidgetInterface,
    TArrowStep,
    TButton,
    TCheckButton,
    TCheckGroup,
    TColor,
    TCombo,
    TDate,
    TDateTime,
    TEntry,
    TField,
    TFile,
    TForm,
    TFormSeparator,
    THidden,
    THtmlEditor,
    TIcon,
    TLabel,
    TLikertScale,
    TMultiCombo,
    TMultiEntry,
    TMultiFile,
    TMultiSearch,
    TNumeric,
    TPassword,
    TRadioButton,
    TRadioGroup,
    TSeekButton,
    TSelect,
    TSlider,
    TSortList,
    TSpinner,
    TText,
    TTime,
    TUniqueSearch,
)


class TelaPage(TPage):
    def on_ver(self, param: Any) -> None: ...

    @staticmethod
    def on_mudar(param: Any) -> None: ...

    @staticmethod
    def on_select(param: Any) -> None: ...


VER = {"class": "TelaPage", "method": "on_ver", "params": {}, "static": False, "post": True}
MUDAR = {**VER, "method": "on_mudar", "static": True}
CORES = {"a": "Azul", 2: "Verde"}
ITENS = [["a", "Azul"], ["2", "Verde"]]


@pytest.fixture(autouse=True)
def tela(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(AdiantiApplicationLoader._carregadas, "TelaPage", TelaPage)
    AdiantiApplicationConfig.load(
        {
            "general": {"application": "teste", "debug": "1", "seed": "x" * 40},
            "permission": {"public_classes": ["TelaPage"]},
        }
    )


def props(campo: Any, tipo: str | None = None) -> dict[str, Any]:
    no = campo.show()
    assert no["type"] == (tipo or type(campo).__name__)
    return dict(no["props"])


def recebe(campo: Any, valor: Any) -> Any:
    with escopo_requisicao({campo.get_name(): valor}):
        return campo.get_post_data()


def mudar() -> TAction:
    return TAction(["TelaPage", "on_mudar"])


# --- comum -------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "criar",
    [
        TArrowStep, TCheckButton, TCheckGroup, TColor, TCombo, TDate, TDateTime, TEntry, TFile, THidden,
        THtmlEditor, TIcon, TLikertScale, TMultiCombo, TMultiEntry, TMultiFile, TMultiSearch, TPassword,
        TRadioButton, TRadioGroup, TSeekButton, TSelect, TSlider, TSortList, TSpinner, TText, TTime,
        TUniqueSearch, lambda nome: TNumeric(nome, 2, ",", "."),
    ],
)  # fmt: skip
def test_props_comuns_a_todo_campo(criar: Callable[[str], TField]) -> None:
    campo = criar("x")
    assert isinstance(campo, AdiantiWidgetInterface)
    campo.set_label("Rótulo")
    campo.set_tip("Dica")
    campo.set_editable(False)
    campo.set_property("placeholder", "Digite")
    campo.set_id("meu_id")
    campo.set_size("50%")
    no: Any = campo.show()
    assert no["id"] == campo.get_id() == "meu_id"
    comuns = {
        "name": "x",
        "label": "Rótulo",
        "tip": "Dica",
        "editable": False,
        "placeholder": "Digite",
        "size": "50%",
    }
    assert comuns.items() <= no["props"].items()


def test_formulario_segue_a_interface() -> None:
    assert isinstance(TForm("f"), AdiantiFormInterface)


def test_validador_passa_limite_e_tipo_para_o_campo() -> None:
    campo = TEntry("e")
    campo.add_validation("E", TEmailValidator())
    campo.add_validation("E", TMinLengthValidator(), [3])
    campo.add_validation("E", TMaxLengthValidator(), [9])
    assert props(campo) == {"name": "e", "input_type": "email", "min_length": 3, "max_length": 9}


def test_aviso_de_valor_e_mostrar_esconder(requisicao: Any) -> None:
    vistos = []
    campo = TEntry("e")
    campo.set_value_callback(lambda c, v: vistos.append((c.get_name(), v)))
    campo.set_value(1)
    assert vistos == [("e", 1)]
    TField.show_field("f", "e")
    TField.hide_field("f", "e")
    assert [c["state"] for c in requisicao.comandos] == ["show", "hide"]


def test_acao_de_campo_tem_que_ser_estatica() -> None:
    campo = TDate("d")
    campo.set_change_action(mudar())
    campo.set_exit_action(mudar())
    campo.set_change_function("calcular")
    campo.set_exit_function("conferir")
    assert props(campo) == {
        "name": "d",
        "mask": "dd/mm/yyyy",
        "change_action": MUDAR,
        "exit_action": MUDAR,
        "change_function": "calcular",
        "exit_function": "conferir",
    }
    with pytest.raises(NucleoError, match="TDate.set_change_action"):
        campo.set_change_action(TAction(["TelaPage", "on_ver"]))
    with pytest.raises(NucleoError):
        campo.set_exit_function("alert(1)")


# --- texto -------------------------------------------------------------------------------------------


def test_entrada_de_texto(requisicao: Any) -> None:
    campo = TEntry("e")
    campo.set_mask("999.999")
    campo.set_inner_icon("fa:user", "left")
    campo.set_completion(["Içara", 2])
    campo.set_delimiter(";")
    campo.set_min_length(2)
    campo.disable_auto_complete()
    campo.enable_toggle_visibility()
    campo.exit_on_enter()
    campo.force_upper_case()
    assert props(campo) == {
        "name": "e",
        "mask": "999.999",
        "inner_icon": {"icon": "fa:user", "side": "left"},
        "completion": ["Içara", "2"],
        "delimiter": ";",
        "min_length": 2,
        "autocomplete": False,
        "toggle_visibility": True,
        "exit_on_enter": True,
        "force_case": "upper",
    }
    TEntry.reload_completion("f", "e", ["x"])
    TEntry.change_mask("f", "e", "99")
    assert requisicao.comandos == [
        {"command": "reload_completion", "form": "f", "field": "e", "items": ["x"]},
        {"command": "change_mask", "form": "f", "field": "e", "mask": "99"},
    ]


def test_mascara_volta_quando_o_banco_guarda_sem_ela() -> None:
    campo = TEntry("cpf")
    campo.set_mask("999.999.999-99", True)
    campo.set_value("11122233344")
    assert props(campo)["value"] == "111.222.333-44"
    campo.set_value("1112")
    assert props(campo)["value"] == "111.2"


def test_numero() -> None:
    campo = TNumeric("v", 2, ",", ".")
    campo.set_allow_negative(False)
    campo.set_value(Decimal("1234.50"))
    assert props(campo) == {
        "name": "v",
        "value": "1234.50",
        "numeric_mask": {
            "decimals": 2,
            "decimal_separator": ",",
            "thousand_separator": ".",
            "allow_negative": False,
        },
    }
    assert recebe(campo, "1.234,50") == "1234.50"
    inteiro = TNumeric("v", 0, ",", ".")
    assert props(inteiro)["numeric_mask"]["decimal_separator"] == ""
    assert recebe(inteiro, "1.234") == "1234"


def test_senha_nunca_volta() -> None:
    campo = TPassword("s")
    campo.set_value("segredo")
    assert props(campo) == {"name": "s"}
    campo.disable_toggle_visibility()
    campo.disable_auto_complete()
    campo.set_max_length(20)
    campo.set_inner_icon("fa:lock")
    assert props(campo) == {
        "name": "s",
        "toggle_visibility": False,
        "autocomplete": False,
        "max_length": 20,
        "inner_icon": {"icon": "fa:lock", "side": "right"},
    }


def test_texto_longo(requisicao: Any) -> None:
    campo = TText("t")
    assert props(campo) == {"name": "t", "height": 100, "vertical_resize": False}
    campo.set_size("100%", 60)
    campo.enable_vertical_resize()
    campo.set_max_length(10)
    campo.force_lower_case()
    assert campo.get_size() == ("100%", 60)
    assert props(campo) == {
        "name": "t",
        "size": "100%",
        "height": 60,
        "vertical_resize": True,
        "max_length": 10,
        "force_case": "lower",
    }
    TText.insert_text("f", "t", "<b>")
    assert requisicao.comandos == [{"command": "insert_content", "form": "f", "field": "t", "content": "<b>"}]


SUJO = (
    '<p onclick="x()" style="color:red;position:fixed">Oi <b>eu</b><script>alert(1)</script></p>'
    '<a href="javascript:x()">a</a><a href="data:text/html,x">b</a><img src="data:image/png;base64,AA==">'
)


def test_html_e_limpo_ao_mostrar_e_ao_receber(requisicao: Any) -> None:
    campo = THtmlEditor("h")
    campo.set_size("100%", 200)
    campo.disable_toolbar()
    campo.set_max_length(500)
    campo.set_value(SUJO)
    limpo = recebe(campo, SUJO)
    assert limpo.startswith('<p style="color: red">Oi <b>eu</b></p>') and "data:image/png" in limpo
    assert not any(ruim in limpo for ruim in ("script", "onclick", "position", "javascript", "text/html"))
    assert props(campo) == {
        "name": "h",
        "value": limpo,
        "size": "100%",
        "height": 200,
        "max_length": 500,
        "toolbar": False,
    }
    THtmlEditor.insert_text("f", "h", "a<b>")
    THtmlEditor.insert_html("f", "h", "<b>x</b><script>y</script>")
    assert [c["content"] for c in requisicao.comandos] == ["a&lt;b&gt;", "<b>x</b>"]


def test_rotulo_separador_e_botao() -> None:
    rotulo = TLabel("Nome", "#f00", 12, "bi", 100)
    rotulo.add(" completo")
    rotulo.set_text_align("right")
    rotulo.enable_toggle_visibility()
    assert props(rotulo) == {
        "value": "Nome completo",
        "color": "#f00",
        "font_size": 12,
        "decoration": "bi",
        "align": "right",
        "width": 100,
        "toggle_visibility": True,
    }
    separador = TFormSeparator("Endereço")
    separador.set_font_color("blue")
    assert props(separador) == {
        "text": "Endereço",
        "font_color": "blue",
        "font_size": 16,
        "separator_color": "#eeeeee",
    }
    botao = TButton("b")
    botao.add_function("calcular")
    botao.set_form_name("f")
    assert props(botao) == {"name": "b", "function": "calcular", "form": "f"}
    with pytest.raises(NucleoError):
        botao.add_function("alert(1)")


# --- escolha -----------------------------------------------------------------------------------------


def test_combo() -> None:
    campo = TCombo("c")
    campo.add_items({">>>1": "Frias", **CORES, "###x": "Fora"})
    campo.reverse()
    assert props(campo)["items"][0] == ["###x", "Fora"]
    campo.add_items(CORES)
    campo.enable_search()
    campo.set_default_option(False)
    campo.set_change_action(mudar())
    campo.set_value(2)
    assert props(campo) == {
        "name": "c",
        "value": "2",
        "items": ITENS,
        "default_option": False,
        "search": True,
        "change_action": MUDAR,
    }
    assert recebe(campo, "2::Verde") == "2" and recebe(campo, "") == ""


@pytest.mark.parametrize("classe", [TCombo, TRadioGroup])
def test_modo_sim_ou_nao(classe: Any) -> None:
    campo = classe("ativo")
    campo.set_value(True)
    campo.set_boolean_mode()
    saida = props(campo)
    assert saida["value"] == "1" and [chave for chave, _ in saida["items"]] == ["1", "2"]
    for valor, esperado in ((False, "2"), ("0", "2"), ("1", "1"), (None, "")):
        campo.set_value(valor)
        assert props(campo)["value"] == esperado
    assert (recebe(campo, "1"), recebe(campo, "2"), recebe(campo, "")) == (True, False, "")
    campo.set_value(True)
    assert campo.get_value() is True


def test_selecao_multipla() -> None:
    campo = TSelect("s")
    campo.add_items(CORES)
    campo.set_size("100%", 150)
    campo.set_value([2])
    assert props(campo) == {
        "name": "s",
        "value": ["2"],
        "items": ITENS,
        "size": "100%",
        "height": 150,
    }
    assert recebe(campo, ["a", "2"]) == ["a", "2"] and recebe(campo, []) == []
    campo.set_value_separator(";")
    campo.set_value("a;2")
    assert props(campo)["value"] == ["a", "2"]
    assert recebe(campo, ["a", "2"]) == "a;2"
    campo.disable_multiple()
    assert recebe(campo, "a") == "a"
    saida = props(campo)
    assert (saida["value"], saida["multiple"]) == ("a", False)


def test_varios_combo_entrada_e_busca() -> None:
    combo = TMultiCombo("m")
    combo.add_items(CORES)
    combo.set_value(["a"])
    assert props(combo) == {"name": "m", "value": ["a"], "items": ITENS}
    livre = TMultiEntry("l")
    livre.set_max_size(3)
    livre.set_value(["x", "y"])
    assert props(livre) == {"name": "l", "value": ["x", "y"], "max_size": 3}
    busca = TMultiSearch("b")
    busca.add_items(CORES)
    busca.set_min_length(1)
    busca.set_max_size(2)
    busca.disable_clear()
    busca.disable_search()
    assert props(busca) == {
        "name": "b",
        "value": [],
        "items": ITENS,
        "min_length": 1,
        "max_size": 2,
        "allow_clear": False,
        "allow_search": False,
    }
    unica = TUniqueSearch("u")
    unica.add_items(CORES)
    unica.set_value(2)
    unica.set_size("100%")
    assert unica.get_size() == "100%"
    assert props(unica) == {
        "name": "u",
        "value": "2",
        "items": ITENS,
        "min_length": 3,
        "size": "100%",
    }
    assert recebe(unica, "2") == "2" and recebe(unica, "") == ""


def test_caixa_e_grupos_de_marcar() -> None:
    caixa = TCheckButton("c")
    caixa.set_index_value(1)
    caixa.set_value(1)
    caixa.set_use_switch()
    caixa.after(TLabel("Aceito"))
    assert props(caixa) == {
        "name": "c",
        "value": "1",
        "index_value": "1",
        "use_switch": True,
        "caption": "Aceito",
    }
    grupo = TCheckGroup("g")
    grupo.add_items(CORES)
    grupo.set_layout("horizontal")
    grupo.set_break_items(2)
    grupo.set_use_button()
    grupo.set_use_switch()
    grupo.set_value(["a"])
    esperado = {
        "name": "g",
        "value": ["a"],
        "items": ITENS,
        "layout": "horizontal",
        "break_items": 2,
        "use_button": True,
        "use_switch": True,
    }
    assert props(grupo) == esperado
    grupo.check_all()
    assert props(grupo) == {**esperado, "value": ["a", "2"]}
    assert recebe(grupo, ["2"]) == ["2"]
    grupo.set_value_separator(",")
    assert recebe(grupo, ["a", "2"]) == "a,2"


def test_opcoes_e_escala(requisicao: Any) -> None:
    grupo = TRadioGroup("r")
    grupo.add_items(CORES)
    grupo.set_value("a")
    assert props(grupo) == {"name": "r", "value": "a", "items": ITENS, "layout": "vertical"}
    solta = TRadioButton("o")
    solta.set_value("sim")
    solta.set_label("Sim")
    solta.set_property("checked", "1")
    assert props(solta, "TRadioGroup") == {
        "name": "o",
        "value": "sim",
        "label": "Sim",
        "items": [["sim", "Sim"]],
    }
    escala = TLikertScale("e")
    escala.add_items(CORES)
    escala.enable_full_width()
    assert props(escala) == {"name": "e", "value": "", "items": ITENS, "full_width": True}
    TRadioGroup.reload("f", "r", {1: "Um"}, {"value": 1})
    TLikertScale.reload("f", "e", {1: "Um"})
    TSelect.reload("f", "s", {1: "Um"}, True)
    assert requisicao.comandos == [
        {"command": "reload_combo", "form": "f", "field": "r", "items": [["1", "Um"]]},
        {"command": "send_data", "form": "f", "data": {"r": 1}},
        {"command": "reload_combo", "form": "f", "field": "e", "items": [["1", "Um"]]},
        {"command": "reload_combo", "form": "f", "field": "s", "items": [["1", "Um"]], "default_option": ""},
    ]


# --- data, número e cor ------------------------------------------------------------------------------


def test_data_e_hora() -> None:
    campo = TDateTime("d")
    for valor in ("2026-12-22 14:30:05", "2026-12-22T14:30:05", datetime(2026, 12, 22, 14, 30)):
        campo.set_value(valor)
        assert props(campo) == {"name": "d", "value": "22/12/2026 14:30", "mask": "dd/mm/yyyy hh:ii"}
        campo.validate()
    assert recebe(campo, "22/12/2026 14:30") == "2026-12-22 14:30"
    campo.set_value(recebe(campo, "31/02/2026 14:30"))
    with pytest.raises(ValidacaoError):
        campo.validate()
    assert TDate.convert_to_mask(["22/12/2026", ""], "dd/mm/yyyy", "yyyy-mm-dd") == ["2026-12-22", ""]


def test_hora() -> None:
    campo = TTime("h")
    for valor in ("14:30", "14:30:05", time(14, 30)):
        campo.set_value(valor)
        assert props(campo) == {"name": "h", "value": "14:30", "mask": "hh:ii"}
    assert recebe(campo, "14:30") == "14:30"
    campo.set_value("25:00")
    with pytest.raises(ValidacaoError):
        campo.validate()


def test_cor_icone_barra_e_passo() -> None:
    cor, icone = TColor("c"), TIcon("i")
    cor.set_value("#1d8a55")
    icone.set_value("fas fa-user-plus")
    icone.set_change_action(mudar())
    assert props(cor) == {"name": "c", "value": "#1d8a55"}
    assert props(icone) == {"name": "i", "value": "fas:user-plus", "change_action": MUDAR}
    barra, passo = TSlider("b"), TSpinner("p")
    barra.set_range(1, 10, 2)
    assert props(barra) == {"name": "b", "value": 1, "min": 1, "max": 10, "step": 2}
    passo.set_value(3)
    passo.set_range(0, 10, 2)
    assert props(passo) == {"name": "p", "value": 0, "min": 0, "max": 10, "step": 2, "stepper": False}
    passo.enable_stepper()
    assert props(passo)["stepper"] is True
    with pytest.raises(NucleoError):
        passo.set_range(0, 10, 0)


# --- busca, etapas e ordem ---------------------------------------------------------------------------


def test_botao_de_busca() -> None:
    campo = TSeekButton("cidade_id", "fa:map")
    campo.set_action(TAction(["TelaPage", "on_ver"], {"x": 1}))
    campo.set_auxiliar(TEntry("cidade_nome"))
    campo.set_form_name("f")
    params = {"x": 1, "receive_field": "cidade_nome", "field_name": "cidade_id", "form_name": "f"}
    abrir = {**VER, "params": params}
    esperado = {
        "name": "cidade_id",
        "size": "100%",
        "icon": "fa:map",
        "action": abrir,
        "exit_action": {**abrir, "method": "on_select", "static": True},
        "auxiliar": {"type": "TEntry", "props": {"name": "cidade_nome"}},
    }
    assert props(campo) == esperado
    campo.set_use_out_event(False)
    del esperado["exit_action"]
    assert props(campo) == esperado
    campo.set_editable(False)
    assert "action" not in props(campo)


def test_etapas(requisicao: Any) -> None:
    campo = TArrowStep("e")
    campo.add_item("Novo", "n", "#111111")
    campo.add_items({"p": "Pago"})
    campo.set_current("Pago")
    campo.set_action(mudar())
    campo.set_height(40)
    campo.set_filled_color("#222222")
    campo.set_hide_text()
    assert props(campo) == {
        "name": "e",
        "value": "p",
        "size": "100%",
        "items": [["n", "Novo", "#111111"], ["p", "Pago"]],
        "action": MUDAR,
        "filled_color": "#222222",
        "filled_font_color": "#ffffff",
        "unfilled_color": "#e8e8e8",
        "unfilled_font_color": "#333333",
        "hide_text": True,
        "height": 40,
    }
    assert recebe(campo, "") is None
    TArrowStep.define_current("f", "e", "n")
    assert requisicao.comandos == [{"command": "send_data", "form": "f", "data": {"e": "n"}}]
    with pytest.raises(NucleoError):
        campo.set_height("alto")


def test_listas_ligadas() -> None:
    um, dois = TSortList("um"), TSortList("dois")
    um.add_items({1: "A", 2: "B", 3: "C"})
    um.connect_to(dois)
    dois.connect_to(um)
    um.set_value(["3", "1"])
    dois.set_value([2])
    dois.set_limit(5)
    dois.set_item_icon("fa:bars")
    dois.set_orientation("horizontal")
    assert props(um) == {
        "name": "um",
        "value": ["3", "1"],
        "items": [["3", "C"], ["1", "A"]],
        "orientation": "vertical",
        "connected_to": ["dois"],
    }
    assert props(dois) == {
        "name": "dois",
        "value": ["2"],
        "items": [["2", "B"]],
        "orientation": "horizontal",
        "limit": 5,
        "connected_to": ["um"],
        "item_icon": "fa:bars",
    }
    assert recebe(um, ["1", "3"]) == ["1", "3"]


# --- arquivo -----------------------------------------------------------------------------------------


def test_arquivo(monkeypatch: pytest.MonkeyPatch) -> None:
    campo = TFile("foto")
    campo.set_allowed_extensions([".JPG", "png"])
    campo.set_limit_upload_size(2)
    campo.enable_image_gallery(80, 60)
    campo.enable_popover("Foto", "{file_name}")
    campo.set_complete_action(mudar())
    campo.set_value("files/pessoa/1/eu.jpg")
    saida = props(campo)
    valor, servico = saida.pop("value"), saida.pop("service")
    assert valor["file_name"] == "eu.jpg" and "files" not in valor["file_id"]
    assert "url" not in valor, "só anexo registrado pelo envio (tests/test_revisao_f3.py)"
    assert servico["class"] == "" and set(servico["params"]) == {"signed"}
    assert saida == {
        "name": "foto",
        "extensions": ["jpg", "png"],
        "limit_size": 2,
        "gallery": {"width": 80, "height": 60},
        "popover": {"title": "Foto", "content": "{file_name}"},
        "complete_action": MUDAR,
    }


def test_arquivo_recusa_caminho_vindo_do_navegador() -> None:
    campo = TFile("foto")
    enviado = {"file_id": "abc", "file_name": "eu.jpg", "url": "/engine/download?signed=x", "path": "/etc"}
    assert recebe(campo, enviado) == {"file_id": "abc", "file_name": "eu.jpg"}
    assert recebe(campo, None) is None
    with pytest.raises(NucleoError):
        recebe(campo, "/etc/passwd")
    varios = TMultiFile("fotos")
    assert recebe(varios, [enviado]) == [{"file_id": "abc", "file_name": "eu.jpg"}]
    for ruim in ("/etc/passwd", ["/etc/passwd"]):
        with pytest.raises(NucleoError):
            recebe(varios, ruim)


def test_varios_arquivos() -> None:
    campo = TMultiFile("fotos")
    assert props(campo)["value"] == []
    campo.set_value({7: "files/a.png", 8: "files/b.png"})
    assert [(v["file_id"], v["file_name"]) for v in props(campo)["value"]] == [("7", "a.png"), ("8", "b.png")]
    campo.set_value([{"file_id": "9", "file_name": "c.png"}])
    assert props(campo)["value"] == [{"file_id": "9", "file_name": "c.png"}]
