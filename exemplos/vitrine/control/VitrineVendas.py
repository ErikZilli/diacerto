from typing import Any

from exemplos.vitrine.control.ClienteList import _reais
from exemplos.vitrine.dados_vitrine import PACOTES
from nucleo.base import TStandardList
from nucleo.control import TAction
from nucleo.widget.container import TPanelGroup
from nucleo.widget.datagrid import (
    TDataGrid,
    TDataGridAction,
    TDataGridActionGroup,
    TDataGridColumn,
    TPageNavigation,
)
from nucleo.widget.form import TCombo, TDate, TEntry, TLabel
from nucleo.widget.util import TDropDown
from nucleo.wrapper import BootstrapDatagridWrapper, BootstrapFormBuilder


class VitrineVendas(TStandardList):
    """Datagrid completo: grupos com subtotal, edição na célula, ações, balão, paginação e exportação."""

    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title("Datagrid completo")
        self.set_database("exemplo")
        self.set_active_record("Venda")
        self.set_default_order("uf, cidade, id", "asc")
        self.set_limit(15)
        self.set_use_toast(True)
        self.add_filter_field("cliente", "like")
        self.add_filter_field("pacote", "=")

        pacote = TCombo("pacote")
        pacote.add_items({nome: nome for nome in PACOTES})
        pacote.set_default_option("Todos")
        self.form = BootstrapFormBuilder("form_vitrine_vendas")
        self.form.set_form_title("Vendas por estado")
        self.form.add_fields([TLabel("Cliente")], [TEntry("cliente")], [TLabel("Pacote")], [pacote])
        self.form.add_action("Buscar", TAction([self, "on_search"]), "fas:magnifying-glass blue")
        self.form.set_data(self.dados_da_busca())

        self.datagrid = BootstrapDatagridWrapper(TDataGrid())
        self.datagrid.add_group("uf", "Estado: ")
        self.datagrid.enable_popover("Venda {id}", "Responsável: <b>{vendedor}</b><br>Pacote: {pacote}")
        colunas = [
            ("id", "Id", "center"),
            ("cliente", "Cliente", "left"),
            ("cidade", "Cidade", "left"),
            ("pacote", "Pacote", "left"),
            ("data", "Data", "center"),
            ("valor", "Valor", "right"),
        ]
        for nome, titulo, lado in colunas:
            coluna = self.datagrid.add_column(TDataGridColumn(nome, titulo, lado))
            if nome in ("cliente", "valor"):
                editar = TDataGridAction([self, "on_inline_edit"])
                editar.set_field("id")
                coluna.set_edit_action(editar)
            if nome == "data":
                coluna.set_transformer(TDate.date2br)
            if nome == "valor":
                coluna.set_transformer(lambda valor: _reais(round(float(valor or 0) * 100)))
                coluna.enable_total("sum")
            if nome in ("id", "cidade", "pacote", "data"):
                coluna.enable_auto_hide(820)

        abrir = TDataGridAction(["VitrineJanela", "on_ver"])
        abrir.set_field("id")
        self.datagrid.add_action(abrir, "Abrir em janela", "far:window-restore blue")
        mais = TDataGridActionGroup("Mais", "fas:ellipsis-vertical")
        mais.add_header("Venda")
        for rotulo, icone, alvo in (
            ("Abrir ao lado", "fas:table-columns", ["VitrineCortina", "on_ver"]),
            ("Excluir", "fas:trash-can red", [self, "on_delete"]),
        ):
            acao = TDataGridAction(alvo)
            acao.set_field("id")
            acao.set_label(rotulo)
            acao.set_image(icone)
            mais.add_action(acao)
        self.datagrid.add_action_group(mais)

        self.page_navigation = TPageNavigation()
        self.page_navigation.set_action(TAction([self, "on_reload"]))
        self.page_navigation.enable_counters()
        exportar = TDropDown("Exportar", "fas:file-export")
        for titulo, formato, icone in (
            ("CSV", "csv", "fas:table blue"),
            ("Excel", "xls", "far:file-excel green"),
            ("PDF", "pdf", "far:file-pdf red"),
            ("XML", "xml", "fas:code"),
        ):
            exportar.add_action(titulo, TAction([self, f"on_export_{formato}"], {"static": "1"}), icone)
        painel = TPanelGroup("Vendas")
        painel.add_header_widget(exportar)
        painel.add(self.datagrid)
        painel.add_footer(self.page_navigation)
        self.add(self.form, painel)
