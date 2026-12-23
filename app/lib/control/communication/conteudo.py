"""O que as telas de wiki e de posts têm em comum: grupos, marcadores e quem pode ver.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from app.lib.control.admin.cadastro import CadastroDoTemplate, lista_de_marcar, marcados, texto
from app.lib.control.communication.pecas import empilhar
from app.lib.control.lista import ListaDoTemplate, sim_ou_nao
from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemGroup import SystemGroup
from app.model.apoio import data_e_hora, onde, transacao
from nucleo.core.excecoes import PermissaoNegadaError
from nucleo.database import TCriteria, TFilter, TTransaction
from nucleo.registry import TSession
from nucleo.validator import TRequiredValidator
from nucleo.widget.base import TElement
from nucleo.widget.form import TCombo, TEntry, THidden, THtmlEditor, TMultiEntry, TRadioGroup

_MAXIMO_DO_MARCADOR = 50


def sim_nao(nome: str, rotulo: str) -> TRadioGroup:
    campo = TRadioGroup(nome)
    campo.add_items({"Y": _t("Yes"), "N": _t("No")})
    campo.set_layout("horizontal")
    campo.set_use_button()
    campo.set_value("Y")
    campo.set_label(rotulo)
    campo.add_validation(rotulo, TRequiredValidator())
    return campo


def escolher_sim_nao(nome: str) -> TCombo:
    campo = TCombo(nome)
    campo.add_items({"Y": _t("Yes"), "N": _t("No")})
    return campo


def so_dos_meus_grupos(ligacao: Any, coluna: str) -> TCriteria:
    """Ativos e compartilhados com um grupo da pessoa. Quem não tem grupo não vê nenhum."""
    grupos = [str(id) for id in TSession.get_value("usergroupids") or ()]
    with transacao("communication"):
        ids = {str(linha[coluna]) for linha in onde(ligacao).load() if str(linha.system_group_id) in grupos}
    criterio = TCriteria()
    criterio.add(TFilter("active", "=", "Y"))
    criterio.add(TFilter("id", "IN", [int(id) for id in sorted(ids, key=int)]))
    return criterio


def etiquetas(tags: Iterable[str]) -> TElement:
    caixa = TElement.tag("div", None, {"class": "etiquetas"})
    for tag in tags:
        caixa.add(TElement.tag("span", tag, {"class": "label label-info"}))
    return caixa


class CadastroDeConteudo(CadastroDoTemplate):
    """Título, conteúdo, grupos e marcadores."""

    def _abrir_conteudo(
        self, modelo: str, lista: str, titulo: str, grupo: Any, tag: Any, coluna: str
    ) -> None:
        self._preparar(modelo, lista, titulo)
        self.set_database("communication")
        self._ligacoes = (grupo, tag, coluna)
        self.set_after_save_callback(self._ligar)
        with TTransaction.open("permission"):
            grupos = SystemGroup.order_by("name").load()
        self._grupos = lista_de_marcar(
            "group_list", (("id", "Id", "center", "12%"), ("name", _t("Name"), "left", "88%")), grupos
        )
        self._tags = TMultiEntry("tags")
        self._tags.set_size("100%")
        self.form.append_page(_t("Details"))
        self.form.add_fields([THidden("id")])
        empilhar(self.form, _t("Title"), texto("title", _t("Title"), True))

    def _fechar_conteudo(self, altura: int = 360) -> None:
        conteudo = THtmlEditor("content")
        conteudo.set_size("100%", altura)
        conteudo.add_validation(_t("Content"), TRequiredValidator())
        empilhar(self.form, _t("Content"), conteudo)
        self.form.append_page(_t("Groups"))
        self.form.add_fields([self._grupos])
        self.form.append_page(_t("Tags"))
        self.form.add_fields([self._tags])
        self._botoes()

    def _ligar(self, objeto: Any, dados: Any) -> None:
        grupo, tag, coluna = self._ligacoes
        for ligacao in (grupo, tag):
            onde(ligacao, **{coluna: objeto.id}).delete()
        for id in marcados(self._grupos):
            grupo.create({coluna: objeto.id, "system_group_id": id})
        for nome in dict.fromkeys(str(t).strip()[:_MAXIMO_DO_MARCADOR] for t in dados.tags or ()):
            if nome:
                tag.create({coluna: objeto.id, "tag": nome})

    def on_edit(self, param: Any = None) -> Any:
        objeto = super().on_edit(param)
        if objeto is not None:
            grupo, tag, coluna = self._ligacoes
            with TTransaction.open("communication"):
                self._grupos.set_value([g.system_group_id for g in onde(grupo, **{coluna: objeto.id}).load()])
                self._tags.set_value([t.tag for t in onde(tag, **{coluna: objeto.id}).order_by("id").load()])
        return objeto


class ListaDeConteudo(ListaDoTemplate):
    """Lista de quem administra. O nome da pessoa vai junto da data."""

    _busca_rapida = "title"

    def _colunas_do_conteudo(self, resumo: Any) -> None:
        self._filtro("Id", TEntry("id"), "=")
        self._filtro(_t("Title"), TEntry("title"))
        self._filtro(_t("Active"), escolher_sim_nao("active"), "=")
        self._coluna("id", "Id", "center", 70)
        self._coluna("title", _t("Title"), transformador=resumo)
        self._coluna("created_at", _t("Created at"), "center", 170, some_em=820, transformador=self._criado)
        self._coluna(
            "updated_at", _t("Updated at"), "center", 170, some_em=1000, transformador=self._alterado
        )

    def _coluna_ativo(self) -> None:
        self._coluna("active", _t("Active"), "center", 100, some_em=500, transformador=sim_ou_nao)

    @staticmethod
    def _quando(pessoa: Any, momento: Any) -> TElement:
        caixa = TElement.tag("div", pessoa.name if pessoa else "", {"class": "resumo"})
        caixa.add(TElement.tag("small", data_e_hora(momento)))
        return caixa

    def _criado(self, valor: Any, objeto: Any) -> TElement:
        return self._quando(objeto.get_author(), valor)

    def _alterado(self, valor: Any, objeto: Any) -> TElement:
        return self._quando(objeto.get_updater(), valor)


class SemExclusao:
    """Lista de quem só lê: os métodos de excluir da herança respondem 403."""

    def on_delete(self, param: Any = None) -> None:
        raise PermissaoNegadaError(_t("Permission denied"))

    def delete(self, param: Any = None) -> None:
        raise PermissaoNegadaError(_t("Permission denied"))

    def on_delete_collection(self, param: Any = None) -> None:
        raise PermissaoNegadaError(_t("Permission denied"))

    def delete_collection(self, param: Any = None) -> None:
        raise PermissaoNegadaError(_t("Permission denied"))
