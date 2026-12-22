"""O que todo cadastro da Administração tem: abre ao lado da lista, avisa e volta para ela.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from app.lib.util.ApplicationTranslator import _t
from nucleo.base import TStandardForm
from nucleo.control import TAction
from nucleo.validator import TMaxLengthValidator, TRequiredValidator
from nucleo.widget.form import TCheckList, TEntry
from nucleo.widget.form.tfield import TField
from nucleo.wrapper import BootstrapFormBuilder


class CadastroDoTemplate(TStandardForm):
    """As ajudas começam com `_`: método sem isso em uma página pode ser chamado pelo navegador."""

    def _preparar(self, modelo: str, lista: str, titulo: str) -> None:
        self.set_page_title(titulo)
        self.set_target_container("adianti_right_panel")
        self.set_database("permission")
        self.set_active_record(modelo)
        self.set_use_toast(True)
        self.set_after_save_action(TAction([lista, "on_reload"]))
        self.form = BootstrapFormBuilder(f"form_{modelo}")

    def _botoes(self) -> None:
        salvar = self.form.add_action(_t("Save"), TAction([self, "on_save"]), "fas:check")
        salvar.add_style_class("btn-primary")
        self.form.add_action_link(_t("Clear"), TAction([self, "on_edit"]), "fas:eraser red")
        self.add(self.form)


def texto(nome: str, rotulo: str = "", obrigatorio: bool = False, maximo: int = 200) -> TEntry:
    campo = TEntry(nome)
    campo.set_size("100%")
    campo.set_max_length(maximo)
    if rotulo:
        campo.add_validation(rotulo, TMaxLengthValidator(), [maximo])
    if obrigatorio:
        campo.add_validation(rotulo, TRequiredValidator())
    return campo


def codigo() -> TEntry:
    campo = TEntry("id")
    campo.set_editable(False)
    campo.set_size(110)
    return campo


def lista_de_marcar(nome: str, colunas: Iterable[tuple[Any, ...]], objetos: Iterable[Any]) -> TCheckList:
    """Colunas `(nome, título, lado, largura[, transformador])`. A segunda tem busca."""
    lista = TCheckList(nome)
    lista.set_id_column("id")
    lista.set_height(260)
    for posicao, (coluna, titulo, lado, largura, *resto) in enumerate(colunas):
        nova = lista.add_column(coluna, titulo, lado, largura)
        if posicao == 1:
            nova.enable_search()
        if resto:
            nova.set_transformer(resto[0])
            nova.enable_auto_hide(820)
    lista.add_items(objetos)
    return lista


def marcados(campo: TField) -> list[int]:
    return [int(id) for id in campo.get_post_data() or ()]
