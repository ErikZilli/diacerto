from typing import Any

from exemplos.vitrine.model.Assinante import PAGAMENTOS, PLANOS, STATUS
from nucleo.base import TStandardList
from nucleo.control import TAction
from nucleo.widget.base import TElement
from nucleo.widget.container import TPanelGroup
from nucleo.widget.datagrid import TDataGrid, TDataGridAction, TDataGridColumn, TPageNavigation
from nucleo.widget.form import TCombo, TDate, TEntry, TLabel
from nucleo.wrapper import BootstrapDatagridWrapper, BootstrapFormBuilder


class AssinanteList(TStandardList):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title("Assinantes")
        self.set_database("exemplo")
        self.set_active_record("Assinante")
        self.set_default_order("id", "desc")
        self.set_use_toast(True)
        self.add_filter_field("nome", "like")
        self.add_filter_field("email", "like")
        for campo in ("plano", "status", "pagamento"):
            self.add_filter_field(campo, "=")

        self.form = BootstrapFormBuilder("form_busca_assinante")
        self.form.set_form_title("Assinantes")
        plano = _combo("plano", {chave: nome for chave, (nome, _) in PLANOS.items()})
        status = _combo("status", {chave: nome for chave, (nome, _) in STATUS.items()})
        pagamento = _combo("pagamento", PAGAMENTOS)
        self.form.add_fields([TLabel("Nome")], [TEntry("nome")], [TLabel("E-mail")], [TEntry("email")])
        self.form.add_fields([TLabel("Plano")], [plano], [TLabel("Status")], [status])
        self.form.add_fields([TLabel("Pagamento")], [pagamento], [], [])
        buscar = self.form.add_action("Buscar", TAction([self, "on_search"]), "fas:magnifying-glass")
        buscar.add_style_class("btn-primary")
        self.form.add_action_link("Novo", TAction(["AssinanteForm", "on_clear"]), "fas:plus green")
        self.form.add_action_link("Limpar", TAction([self, "on_clear"]), "fas:eraser red")
        self.form.set_data(self.dados_da_busca())

        self.datagrid = BootstrapDatagridWrapper(TDataGrid())
        for nome, titulo, lado, transformador in (
            ("id", "Id", "center", None),
            ("nome", "Nome", "left", None),
            ("plano", "Plano", "left", lambda valor, objeto: f"{PLANOS[valor][0]} {objeto.ciclo}"),
            ("pagamento", "Pagamento", "left", lambda valor: PAGAMENTOS.get(valor, "")),
            ("proxima", "Próxima cobrança", "center", lambda valor: TDate.date2br(valor) if valor else ""),
            ("valor", "Valor", "right", _reais),
            ("status", "Status", "center", _etiqueta),
        ):
            coluna = TDataGridColumn(nome, titulo, lado)
            coluna.set_action(TAction([self, "on_reload"], {"order": nome}))
            if transformador:
                coluna.set_transformer(transformador)
            if nome not in ("nome", "status"):
                coluna.enable_auto_hide(820)
            self.datagrid.add_column(coluna)
        for titulo, icone, alvo in (
            ("Editar", "fas:pen-to-square blue", ["AssinanteForm", "on_edit"]),
            ("Excluir", "fas:trash-can red", [self, "on_delete"]),
        ):
            acao = TDataGridAction(alvo)
            acao.set_field("id")
            self.datagrid.add_action(acao, titulo, icone)

        self.page_navigation = TPageNavigation()
        self.page_navigation.set_action(TAction([self, "on_reload"]))
        self.add(self.form, TPanelGroup.pack(None, self.datagrid, self.page_navigation))

    def on_clear(self, param: Any) -> None:
        self.clear_filters()
        self.on_reload()


def _combo(nome: str, itens: dict[str, str]) -> TCombo:
    campo = TCombo(nome)
    campo.add_items(itens)
    campo.set_default_option("Todos")
    return campo


def _reais(centavos: int) -> str:
    return "R$ " + f"{centavos / 100:,.2f}".translate(str.maketrans(",.", ".,"))


def _etiqueta(status: str) -> TElement:
    nome, cor = STATUS[status]
    return TElement.tag("span", nome, {"class": f"label label-{cor}"})
