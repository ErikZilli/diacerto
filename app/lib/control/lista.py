"""O que toda lista do template tem: busca rápida, filtros ao lado, exportar e itens por página.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from app.lib.menu import MENUS
from app.lib.util.ApplicationTranslator import _t
from nucleo.base import TStandardList
from nucleo.control import TAction
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.excecoes import NucleoError
from nucleo.database import TConnection
from nucleo.registry import TSession
from nucleo.widget.base import TElement
from nucleo.widget.container import THBox, TPanelGroup
from nucleo.widget.datagrid import TDataGrid, TDataGridAction, TDataGridColumn, TPageNavigation
from nucleo.widget.form import TButton, TEntry, TForm, TLabel
from nucleo.widget.form.tfield import TField
from nucleo.widget.menu import TMenuParser
from nucleo.widget.util import TDropDown
from nucleo.wrapper import BootstrapDatagridWrapper, BootstrapFormBuilder

LIMITES = (10, 20, 50, 100, 1000)
_MENU = MENUS / "menu.xml"


class SystemStandardList(TStandardList):
    """As ajudas começam com `_`: método sem isso em uma página pode ser chamado pelo navegador."""

    _busca_rapida: str | None = "name"

    @staticmethod
    def _sim_ou_nao(valor: Any) -> TElement:
        """Transformador de coluna: o selo verde ou vermelho."""
        return sim_ou_nao(valor)

    def _preparar(
        self, banco: str, modelo: str, titulo: str, ordem: str = "id", direcao: str = "asc"
    ) -> None:
        self.set_page_title(titulo)
        self.set_database(banco)
        tipo = (TConnection.get_database_info(banco) or {}).get("type")
        self._parecido = "ilike" if tipo == "pgsql" else "like"  # sem diferenciar maiúscula nos dois
        self.set_active_record(modelo)
        self.set_default_order(ordem, direcao)
        self.set_limit(TSession.get_value(f"{type(self).__name__}_limit") or LIMITES[0])
        self.set_after_search_callback(lambda grade, dados: self._mostrar_busca())
        self.set_use_toast(True)
        self.form = BootstrapFormBuilder(f"form_search_{type(self).__name__}")
        self.datagrid = BootstrapDatagridWrapper(TDataGrid())

    def _filtro(
        self,
        rotulo: str,
        campo: TField,
        operador: str | None = None,
        coluna: str | None = None,
        transformador: Callable[[Any], Any] | None = None,
    ) -> None:
        campo.set_size("100%")
        nome = campo.get_name()
        self.add_filter_field(coluna or nome, operador or self._parecido, nome, transformador)
        self.form.add_fields([TLabel(rotulo)], [campo])

    def _coluna(
        self,
        nome: str,
        titulo: str,
        lado: str = "left",
        largura: Any = None,
        ordena: bool = True,
        some_em: int | None = None,
        transformador: Callable[..., Any] | None = None,
    ) -> TDataGridColumn:
        coluna = TDataGridColumn(nome, titulo, lado, largura)
        if ordena:
            coluna.set_action(TAction([self, "on_reload"], {"order": nome}))
        if some_em:
            coluna.enable_auto_hide(some_em)
        if transformador is not None:
            coluna.set_transformer(transformador)
        self.datagrid.add_column(coluna)
        return coluna

    def _acao(
        self,
        rotulo: str,
        alvo: list[Any],
        icone: str,
        campos: tuple[str, ...] = ("id",),
        grava: bool = False,
        se: Callable[[Any], bool] | None = None,
        parametros: Mapping[str, Any] | None = None,
    ) -> None:
        acao = TDataGridAction(alvo, parametros)
        acao.set_field(campos[0])
        acao.set_fields(list(campos))
        if grava:
            acao.set_post()
        if se is not None:
            acao.set_display_condition(se)
        self.datagrid.add_action(acao, rotulo, icone)

    def _editar_e_excluir(self, cadastro: str, exclui: bool = True) -> None:
        self._acao(_t("Edit"), [cadastro, "on_edit"], "far:edit blue")
        if exclui:
            self._acao(_t("Delete"), [self, "on_delete"], "far:trash-alt red")

    def _montar(self, cadastro: str | None = None) -> None:
        """Junta tudo no painel. `cadastro` é a classe do botão de incluir."""
        buscar = self.form.add_action(_t("Find"), TAction([self, "on_search"]), "fas:search")
        buscar.add_style_class("btn-primary")
        self.form.add_action_link(_t("Clear"), TAction([self, "on_clear_filters"]), "fas:eraser red")
        self.form.set_data(self.dados_da_busca())

        self.page_navigation = TPageNavigation()
        self.page_navigation.enable_counters()
        self.page_navigation.set_action(TAction([self, "on_reload"]))

        painel = TPanelGroup()
        cabecalho = THBox()  # quebra em mais de uma linha no celular
        painel.add_header_widget(cabecalho)
        if self._busca_rapida:
            self._rapida = TEntry(self._busca_rapida)
            self._rapida.set_property("aria-label", _t("Search"))
            self._rapida.set_property("placeholder", _t("Search"))
            procurar = TButton.create("find", [self, "on_search"], "", "fas:search")
            procurar.set_tip(_t("Find"))
            procurar.set_default()
            form = TForm(f"form_quick_search_{type(self).__name__}")
            form.add_field(self._rapida)
            form.add_field(procurar)
            self._rapida.set_size(150)
            form.add(THBox.pack(self._rapida, procurar))
            cabecalho.add(form)
        if cadastro:
            novo = TButton.create("new", [cadastro, "on_edit"], _t("New"), "fas:plus green")
            novo.set_action(TAction([cadastro, "on_edit"]), post=False)
            cabecalho.add(novo)
        self._filtros_ao_lado = TButton("filters")
        self._filtros_ao_lado.set_image("fas:filter")
        cabecalho.add(self._filtros_ao_lado)
        self._mostrar_busca()

        exportar = TDropDown(_t("Export"), "fas:list")
        for rotulo, formato, icone in (
            (_t("Save as CSV"), "csv", "fas:table blue"),
            (_t("Save as PDF"), "pdf", "far:file-pdf red"),
            (_t("Save as XML"), "xml", "fas:code green"),
        ):
            exportar.add_action(rotulo, TAction([self, f"on_export_{formato}"], {"static": "1"}), icone)
        cabecalho.add(exportar)
        por_pagina = TDropDown(str(self._limit), "fas:list-ol")
        for limite in LIMITES:
            por_pagina.add_action(
                str(limite), TAction([self, "on_change_limit"], {"static": "1", "limit": str(limite)})
            )
        cabecalho.add(por_pagina)
        painel.add(self.datagrid)
        painel.add_footer(self.page_navigation)
        self.add(painel)

    def _mostrar_busca(self) -> None:
        """Quantos filtros valem agora e o texto da busca rápida."""
        quantos = TSession.get_value(f"{type(self).__name__}_filter_counter")
        rotulo = f"{_t('Filters')} ({quantos})" if quantos else _t("Filters")
        self._filtros_ao_lado.set_action(TAction([self, "on_show_curtain_filters"]), rotulo, post=False)
        if self._busca_rapida:
            self._rapida.set_value(getattr(self.dados_da_busca(), self._busca_rapida, None) or "")

    def on_show_curtain_filters(self, param: Any = None) -> None:
        """Mostra só o formulário de busca, ao lado da lista."""
        self._loaded = True  # não há lista para carregar
        self.set_page_title(_t("Filters"))
        self.set_target_container("adianti_right_panel")
        self.clear_children()
        self.add(self.form)

    def on_clear_filters(self, param: Any = None) -> None:
        self.clear_filters()
        self._mostrar_busca()
        self.on_reload({})

    @classmethod
    def on_change_limit(cls, param: Any) -> None:
        limite = str(param.get("limit"))
        if limite not in map(str, LIMITES):
            raise NucleoError(_t("Invalid parameter (^1) in ^2", limite, "limit"))
        TSession.set_value(f"{cls.__name__}_limit", int(limite))
        AdiantiCoreApplication.load_page(cls.__name__, "on_reload")


ListaDoTemplate = SystemStandardList  # o nome nas telas com import explícito


def sim_ou_nao(valor: Any) -> TElement:
    sim = bool(valor) and valor != "N"
    return TElement.tag(
        "span", _t("Yes") if sim else _t("No"), {"class": f"label label-{'success' if sim else 'danger'}"}
    )


def caminho_no_menu(classe: Any) -> str:
    return " » ".join(TMenuParser(_MENU).get_path(str(classe)) or ())
