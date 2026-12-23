from typing import Any

from exemplos.vitrine.control.VitrineJanela import ficha
from nucleo.control import TPage
from nucleo.widget.container import TVBox


class VitrineCortina(TPage):
    """Página que abre no painel ao lado, sem sair da lista."""

    def __init__(self, param: Any = None) -> None:
        super().__init__()
        self.set_page_title("Venda")
        self.set_target_container("adianti_right_panel")

    def on_ver(self, param: Any) -> None:
        self.add(TVBox.pack(*ficha(param)))
