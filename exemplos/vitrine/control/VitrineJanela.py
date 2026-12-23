from typing import Any

from exemplos.vitrine.control.AssinanteList import _reais
from exemplos.vitrine.model.Venda import Venda
from nucleo.control import TAction, TWindow
from nucleo.core.excecoes import NucleoError
from nucleo.database import TTransaction
from nucleo.widget.container import TVBox
from nucleo.widget.form import TDate
from nucleo.widget.util import TActionLink, TTextDisplay


def ficha(param: Any) -> list[Any]:
    """Os dados de uma venda, para a janela e para o painel ao lado."""
    try:
        chave = int((param or {}).get("key") or 0)
    except ValueError:
        chave = 0
    with TTransaction.open("exemplo"):
        venda = Venda.find(chave)
    if venda is None:
        raise NucleoError("Venda não encontrada.")
    return [
        TTextDisplay(f"{venda.cliente}, {venda.cidade}/{venda.uf}", None, 18, "b"),
        TTextDisplay(f"Plano {venda.plano}, vendido por {venda.vendedor}"),
        TTextDisplay(f"{TDate.date2br(venda.data)}, {_reais(round(venda.valor * 100))}"),
    ]


class VitrineJanela(TWindow):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_title("Detalhes da venda")
        self.set_size(520, None)

    def on_ver(self, param: Any) -> None:
        fechar = TActionLink("Fechar", TAction([self, "on_fechar"], {"static": "1"}), icon="fas:xmark")
        fechar.add_style_class("btn btn-default")
        self.add(TVBox.pack(*ficha(param), fechar))

    @staticmethod
    def on_fechar(param: Any = None) -> None:
        TWindow.close_window("VitrineJanela")
