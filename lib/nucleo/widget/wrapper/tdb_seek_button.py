"""Código com busca pronta em uma tabela.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.control.taction import TAction
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.database import TCriteria
from nucleo.database.trecord import resolver_classe
from nucleo.widget.form.tfield import TField
from nucleo.widget.form.tseek_button import TSeekButton
from nucleo.widget.wrapper.adianti_database_widget_trait import (
    AdiantiDatabaseWidgetTrait,
    exigir,
    rotulos_das_chaves,
)


class TDBSeekButton(AdiantiDatabaseWidgetTrait, TSeekButton):
    def __init__(
        self,
        name: str,
        database: str,
        form: str,
        model: Any,
        display_field: str,
        receive_key: str | None = None,
        receive_display_field: str | None = None,
        criteria: TCriteria | None = None,
        operator: str = "like",
    ) -> None:
        """`form` é o formulário que recebe a chave em `receive_key` e a descrição no outro campo."""
        super().__init__(name)
        exigir("TDBSeekButton", database=database, model=model, display_field=display_field)
        self._busca: dict[str, Any] = {
            "database": database,
            "model": model if isinstance(model, str) else model.__name__,
            "display_field": display_field,
            "receive_key": receive_key or name,
            "receive_field": receive_display_field or "",
            "parent": form,
            "mask": None,
            "label": None,
            "criteria": criteria,
        }
        self.set_operator(operator)

    def set_criteria(self, criteria: TCriteria) -> None:
        self._mudar(criteria=criteria)

    def set_operator(self, operator: str) -> None:
        self._mudar(operator="ilike" if operator == "ilike" else "like")

    def set_display_mask(self, mask: str) -> None:
        self._mudar(mask=mask)

    def set_display_label(self, label: str) -> None:
        """Título da coluna de descrição na janela."""
        self._mudar(label=label)

    def set_auxiliar(self, object: Any) -> None:
        super().set_auxiliar(object)
        if isinstance(object, TField):
            self._mudar(receive_field=object.get_name())

    def _mudar(self, **dados: Any) -> None:
        from nucleo.base.tstandard_seek import TStandardSeek

        self._busca.update(dados)
        rotulo = self._busca["label"] or AdiantiCoreTranslator.translate("Description")
        busca = {**self._busca, "label": rotulo}
        self._action = TAction(
            ["TStandardSeek", "on_setup"], {"signed": TStandardSeek.assinar_busca(**busca)}
        )

    def set_value(self, value: Any) -> None:
        """Preenche também o campo ao lado com a descrição do registro."""
        super().set_value(value)
        if not isinstance(self._auxiliar, TField) or value in (None, ""):
            return
        self._auxiliar.set_value(next(iter(self._rotulo().values()), None))

    def _rotulo(self) -> dict[str, str]:
        """O registro escolhido, se passa no critério."""
        regra = {
            **self._busca,
            "key": resolver_classe(self._busca["model"]).get_primary_key(),
            "mask": self._busca["mask"] or f"{{{self._busca['display_field']}}}",
            "id_text": False,
        }
        return rotulos_das_chaves(regra, [self._value])

    def _chaves_aceitas(self, escolhidas: set[str]) -> set[str]:
        return escolhidas if self._rotulo() else set()
