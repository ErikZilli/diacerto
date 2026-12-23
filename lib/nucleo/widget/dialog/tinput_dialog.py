"""Formulário em uma janela por cima da página.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.control.taction import TAction
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.contexto import emitir_comando
from nucleo.core.excecoes import NucleoError
from nucleo.core.json_contrato import para_json
from nucleo.widget.base.telement import desenhar
from nucleo.widget.form.tbutton import TButton

_t = AdiantiCoreTranslator.translate


class TInputDialog:
    def __init__(self, title_msg: str, form: Any, action: TAction | None = None, caption: str = "") -> None:
        """Os botões do formulário fecham a janela, menos os de ação com o parâmetro `stay-open` = 1.

        Formulário sem botões próprios (TForm) ganha um, com `action` e `caption`.
        """
        if hasattr(form, "get_action_buttons"):
            botoes: list[TButton] = form.get_action_buttons()
        elif action is None:
            raise NucleoError(_t("Method ^1 must receive a parameter of type ^2", "TInputDialog", "TAction"))
        else:
            botao = TButton(f"btn_{form.get_name()}")
            botao.set_action(action, caption or "OK")
            form.add_field(botao)
            form.add(botao)
            botoes = [botao]
        for botao in botoes:
            acao = botao.get_action()
            if acao is None or str(acao.get_parameter("stay-open")) != "1":
                botao.set_close_window()
        titulo = title_msg or _t("Input")
        pagina = {
            "class": "TInputDialog",
            "title": titulo,
            "target": "window",
            "window": {"width": 500, "modal": True},
            "tree": {"type": "TPage", "children": desenhar([form])},
        }
        emitir_comando("open_window", page=para_json(pagina))
