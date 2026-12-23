from typing import Any

from exemplos.vitrine.model.Cidade import Cidade
from exemplos.vitrine.model.Venda import Venda
from nucleo.control import TAction, TPage
from nucleo.database import TCriteria, TRepository, TTransaction
from nucleo.util.std_class import StdClass
from nucleo.widget.container import TPanelGroup
from nucleo.widget.dialog import TToast
from nucleo.widget.util import (
    TBarcodeDisplay,
    TBreadCrumb,
    TCardView,
    TIconView,
    TPageStep,
    TProgressBar,
    TQRCodeDisplay,
    TTimeline,
    TTreeView,
)


class VitrinePecas(TPage):
    """Linha do tempo, árvore, cartões, ícones e peças pequenas."""

    def __init__(self, param: Any = None) -> None:
        super().__init__()
        self.set_page_title("Timeline, árvore e cartões")
        with TTransaction.open("exemplo"):
            ultimas = TRepository(Venda).load(
                TCriteria.create({}, {"order": "data", "direction": "desc", "limit": 5})
            )
            cidades = TRepository(Cidade).load(TCriteria.create({}, {"order": "uf, nome"}))
        ver = TAction([VitrinePecas, "on_ver"], {"static": "1"})

        linha = TTimeline()
        linha.set_time_display_mask("dd/mm/yyyy")
        linha.set_use_both_sides()
        for i, venda in enumerate(ultimas):
            lado = ("left", "right")[i % 2]
            conteudo = "Pacote <b>{pacote}</b> em {cidade}, com {vendedor}."
            linha.add_item(
                venda.id, "{cliente}", conteudo, venda.data, "fas:cart-shopping bg-green", lado, venda
            )
        linha.set_final_icon("fas:flag bg-gray")

        arvore = TTreeView()
        arvore.set_item_icon("fas:location-dot blue")
        arvore.set_item_action(ver)
        por_estado: dict[str, dict[str, str]] = {}
        for cidade in cidades:
            por_estado.setdefault(cidade.uf, {})[str(cidade.id)] = cidade.nome
        arvore.from_array(por_estado)

        cartoes = TCardView()
        cartoes.set_title_attribute("cliente")
        cartoes.set_item_template("<b>{pacote}</b><br>{cidade}/{uf}")
        abrir = TAction(["VitrineJanela", "on_ver"], {"key": "{id}"})
        cartoes.add_action(abrir, "Abrir", "far:window-restore blue")
        for venda in ultimas:
            cartoes.add_item(venda)

        icones = TIconView()
        icones.set_icon_attribute("icone")
        icones.set_label_attribute("nome")
        icones.set_info_attributes(["id"])
        icones.add_context_menu_option("Ver", TAction([VitrinePecas, "on_ver"], {"static": "1"}), "far:eye")
        for id_, nome, icone in (
            (1, "Contratos", "far:folder"),
            (2, "Recibo.pdf", "far:file-pdf"),
            (3, "Foto.png", "far:image"),
        ):
            icones.add_item(StdClass(id=id_, nome=nome, icone=icone))

        etapas = TPageStep()
        for nome in ("Cadastro", "Pacote", "Pagamento"):
            etapas.add_item(nome)
        etapas.select("Pacote")
        barra = TProgressBar()
        barra.set_mask("{value}% da meta")
        barra.set_value(72)
        for titulo, *pecas in (
            ("Linha do tempo: últimas vendas", linha),
            ("Árvore: cidades por estado", arvore),
            ("Cartões", cartoes),
            ("Ícones (botão direito abre o menu)", icones),
            (
                "Caminho, etapas e progresso",
                TBreadCrumb.create(["Início", "Vitrine", "Peças"]),
                etapas,
                barra,
            ),
            ("Códigos", TQRCodeDisplay("https://exemplo.com.br"), TBarcodeDisplay("PYLAR-2026")),
        ):
            painel = TPanelGroup(titulo)
            painel.add(*pecas)
            self.add(painel)

    @staticmethod
    def on_ver(param: Any) -> None:
        TToast.show(
            "info",
            f"Escolhido: {param.get('value') or param.get('key') or param.get('id') or ''}",
        )
