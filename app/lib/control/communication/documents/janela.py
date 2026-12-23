"""Base das janelas de documentos.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.util.ApplicationTranslator import _t
from nucleo.control import TAction, TWindow
from nucleo.wrapper import BootstrapFormBuilder


class JanelaDeDocumentos(TWindow):
    """As ajudas começam com `_`: método sem isso em uma página pode ser chamado pelo navegador."""

    def _preparar(self, titulo: str, largura: int = 560) -> None:
        self.set_size(largura, None)
        self.set_min_width(0.9, largura)
        self.set_title(titulo)
        self.form = BootstrapFormBuilder(f"form_{type(self).__name__}")

    def _salvar(self, rotulo: str | None = None) -> None:
        botao = self.form.add_action(
            rotulo or _t("Save"), TAction([self, "on_save"], {"static": "1"}), "fas:check"
        )
        botao.add_style_class("btn-primary")

    def on_save(self, param: Any = None) -> None:
        raise NotImplementedError
