"""Um teste para cada achado de docs/revisao/2026-12-22-seguranca-comunicacao.md."""

from __future__ import annotations

import json
from typing import Any

import pytest

from nucleo.util.html_seguro import FUNDO, MARCAS, limpar_html
from tests.apoio_app import bancos, bancos_vazios
from tests.apoio_telas import Navegador, config_do_app, erros, navegador
from tests.test_app_telas_admin import admin
from tests.test_app_telas_comunicacao import mensagem, texto_da
from tests.test_app_telas_documentos import LISTA, ana, documento

# --- 6: HTML muito aninhado ------------------------------------------------------------------------------


def test_html_muito_aninhado_perde_as_marcas_do_fundo_e_nao_o_texto() -> None:
    fundo = "<div>" * 2000 + "oi" + "</div>" * 2000 + "<b title='a>b'>fim</b><br>"
    limpo = limpar_html(fundo)
    assert limpo.count("<div>") == limpo.count("</div>") == FUNDO
    assert "oi" in limpo and limpo.endswith('">fim</b><br>')
    raso = "<ul><li><p>um<br>dois</p></li></ul>" * 200
    assert limpar_html(raso) == raso


def test_html_com_marcas_demais_vira_so_o_texto() -> None:
    limpo = limpar_html("<div>" * (MARCAS + 1) + "a &lt;b&gt; c<script>")
    assert "a &lt;b&gt; c" in limpo and "<" not in limpo


def test_mensagem_e_documento_muito_aninhados_abrem(ana: Navegador) -> None:
    fundo = "<div>" * 2000 + "oi" + "</div>" * 2000
    for aberta in (
        ana("SystemMessageFormView", "on_view", id=mensagem(message=fundo)),
        ana(LISTA, "on_view", id=documento("Fundo", content=fundo, content_type="html")),
    ):
        assert ana.status == 200 and not erros(aberta) and "oi" in texto_da(aberta)
