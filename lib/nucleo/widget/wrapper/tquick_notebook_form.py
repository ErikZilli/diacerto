"""TQuickForm com abas.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.widget.container import TNotebook, TTable, TVBox
from nucleo.widget.form.tbutton import TButton
from nucleo.widget.wrapper.tquick_form import TQuickForm


class TQuickNotebookForm(TQuickForm):
    def __init__(self, name: str = "my_form") -> None:
        super().__init__(name)
        self._notebook: Any = TNotebook()
        self._caixa = TVBox()
        self._table.set_property("width", "100%")
        self._caixa.add(self._table)
        self._children = [self._caixa]

    def set_notebook_wrapper(self, notebook: Any) -> None:
        """Troca o TNotebook, por exemplo por um BootstrapNotebookWrapper. Chame antes de append_page."""
        self._notebook = notebook

    def append_page(self, title: str, container: TTable | None = None) -> None:
        """Os próximos campos entram nesta aba."""
        if container is None:
            container = TTable()
            container.set_property("width", "100%")
        if self._notebook.get_page_count() == 0:
            self._caixa.add(self._notebook)
        self._table = container
        self._notebook.append_page(title, container)
        self._field_positions = 0

    def _botao(self, botao: TButton) -> TButton:
        if self._actions_container is None:  # os botões ficam embaixo das abas, em uma tabela só deles
            pagina, self._table = self._table, TTable()
            self._table.set_property("width", "100%")
            self._caixa.add(self._table)
            super()._botao(botao)
            self._table = pagina
            return botao
        return super()._botao(botao)
