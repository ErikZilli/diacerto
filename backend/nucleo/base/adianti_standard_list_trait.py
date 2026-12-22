"""Lista completa: busca, edição na célula, exclusão de um ou de vários e exportação.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import json
from typing import Any

from nucleo.base.adianti_standard_collection_trait import AdiantiStandardCollectionTrait
from nucleo.base.adianti_standard_control_trait import exigir_chave
from nucleo.base.adianti_standard_list_export_trait import AdiantiStandardListExportTrait
from nucleo.base.carga import ExclusaoDaLista
from nucleo.control.taction import TAction
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import NucleoError
from nucleo.core.permissao import exige_permissao_de, metodo_web
from nucleo.database import TTransaction
from nucleo.widget.dialog import TQuestion

_t = AdiantiCoreTranslator.translate


class AdiantiStandardListTrait(
    AdiantiStandardCollectionTrait, ExclusaoDaLista, AdiantiStandardListExportTrait
):
    formgrid: Any = None

    def enable_total_row(self) -> None:
        """Rodapé com o total de registros."""

        def por_total(datagrid: Any, information: dict[str, Any]) -> None:
            visiveis = [coluna for coluna in datagrid.get_columns() if coluna.is_visible()]
            if visiveis:
                datagrid.set_footer({visiveis[0].get_name(): f"{information['count']} {_t('Records')}"})

        self.set_after_load_callback(por_total)

    @metodo_web
    def on_inline_edit(self, param: Any = None) -> None:
        """Grava uma célula. Só aceita coluna que a página declarou editável."""
        try:
            banco, modelo = self._definicoes()
            chave = exigir_chave(param)
            campo = str(param.get("field") or "")
            colunas = self.datagrid.get_columns()
            if campo not in [c.get_name() for c in colunas if c.get_edit_action() is not None]:
                raise NucleoError(_t("Invalid parameter (^1) in ^2", campo, "field"))
            with TTransaction.open(banco):
                self._conferir_criterio(modelo, chave)
                objeto = modelo(chave)
                setattr(objeto, campo, param.get("value"))
                objeto.store()
            self._recarregar(param)
            self._avisar(_t("Record updated"))
        except Exception as erro:
            AdiantiCoreApplication.mostrar_erro(erro)

    @exige_permissao_de("on_delete")
    def on_delete_collection(self, param: Any = None) -> None:
        """Pergunta antes de excluir as linhas marcadas (campos `check<id>` do formgrid)."""
        dados = self.formgrid.get_data()
        self.formgrid.set_data(dados)
        marcados = [nome[5:] for nome, valor in dados if nome.startswith("check") and valor == "on"]
        if not marcados:
            return
        acao = TAction([self, "delete_collection"])
        limpos = {k: v for k, v in (param or {}).items() if not k.startswith("check")}
        acao.set_parameters({**limpos, "selected": marcados})
        acao.set_post()
        TQuestion(_t("Do you really want to delete ?"), acao, label_yes=_t("Delete"))

    @exige_permissao_de("on_delete_collection", "on_delete")
    def delete_collection(self, param: Any = None) -> None:
        """Exclui todos ou nenhum."""
        try:
            banco, modelo = self._definicoes()
            marcados = _lista((param or {}).get("selected"))
            if not marcados:
                return
            with TTransaction.open(banco):
                for id_ in marcados:
                    self._conferir_criterio(modelo, id_)
                    modelo().delete(id_)
            self._recarregar({k: v for k, v in param.items() if k != "selected"})
            self._avisar(_t("Records deleted"))
        except Exception as erro:
            AdiantiCoreApplication.mostrar_erro(erro)


def _lista(valor: Any) -> list[Any]:
    if isinstance(valor, str):
        try:
            valor = json.loads(valor)
        except ValueError:
            valor = None
    if valor is None:
        return []
    if not isinstance(valor, list) or not all(isinstance(i, str | int) and i != "" for i in valor):
        raise NucleoError(_t("Invalid parameter (^1) in ^2", "selected", "param"))
    return valor
