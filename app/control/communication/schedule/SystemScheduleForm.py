"""Cadastro de uma tarefa agendada.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from app.lib.control.admin.cadastro import CadastroDoTemplate, texto
from app.lib.control.communication.conteudo import sim_nao
from app.lib.control.communication.schedule.textos import dias_da_semana, tipos
from app.lib.util.ApplicationTranslator import _t
from app.service.system.SystemProgramService import SystemProgramService
from app.service.system.SystemScheduleService import CAMPOS_DO_TIPO
from nucleo.control import TAction
from nucleo.core.excecoes import NucleoError
from nucleo.database import TTransaction
from nucleo.validator import TRequiredValidator
from nucleo.widget.form import TCombo, THidden, TLabel, TRadioGroup

_FORM = "form_SystemSchedule"


class SystemScheduleForm(CadastroDoTemplate):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar("SystemSchedule", "SystemScheduleList", _t("Schedule"))
        self.set_database("communication")
        tarefas = SystemProgramService.get_cron_service_class_entries()
        # o TCombo corta a chave no `::`
        tarefa = _escolha("class_method", {k.replace("::", "."): rotulo for k, rotulo in tarefas.items()})
        tarefa.add_validation(_t("Method"), TRequiredValidator())
        tipo = TRadioGroup("schedule_type")
        tipo.add_items(tipos())
        tipo.set_layout("horizontal")
        tipo.set_use_button()
        tipo.set_value("D")
        tipo.set_change_action(TAction([self, "on_change_type"], {"static": "1"}))
        tipo.add_validation(_t("Type"), TRequiredValidator())
        self._tarefas = tarefa.get_items()
        self._quando = {
            "monthday": (_t("Month day"), _dois_digitos(range(1, 32))),
            "weekday": (_t("Week day"), dias_da_semana()),
            "hour": (_t("Hour"), _dois_digitos(range(24))),
            "minute": (_t("Minute"), _dois_digitos(range(0, 60, 5))),
        }
        self.form.add_fields([THidden("id")])
        self.form.add_fields([TLabel(_t("Title"))], [texto("title", _t("Title"), True)])
        self.form.add_fields([TLabel(_t("Method"))], [tarefa])
        self.form.add_fields([TLabel(_t("Type"))], [tipo])
        for nome, (rotulo, itens) in self._quando.items():
            self.form.add_fields([TLabel(rotulo)], [_escolha(nome, itens)])
        self.form.add_fields([TLabel(_t("Active"))], [sim_nao("active", _t("Active"))])
        self._botoes()

    def on_change_type(self, param: Any) -> None:
        """Só ficam abertos os campos que o tipo usa."""
        usados = CAMPOS_DO_TIPO.get(str((param or {}).get("schedule_type")), ())
        for nome in self._quando:
            (TCombo.enable_field if nome in usados else TCombo.disable_field)(_FORM, nome)

    def on_edit(self, param: Any = None) -> Any:
        tarefa = super().on_edit(param)
        if tarefa is not None:
            self.form.get_field("class_method").set_value(f"{tarefa.class_name}.{tarefa['method']}")
            for nome in self._quando:  # o PostgreSQL completa char(2) com espaço
                self.form.get_field(nome).set_value(str(tarefa[nome] or "").strip())
        self.on_change_type({"schedule_type": tarefa.schedule_type if tarefa is not None else "D"})
        return tarefa

    def on_save(self, param: Any = None) -> Any:
        try:
            self.form.validate()
            banco, modelo = self._definicoes()
            tarefa = self.form.get_data(modelo)
            escolhida, tipo = str(self.form.get_data().class_method), str(tarefa.schedule_type)
            # o TCombo e o TRadioGroup não recusam opção inventada
            if escolhida not in self._tarefas or tipo not in CAMPOS_DO_TIPO:
                raise NucleoError(_t("Invalid parameter (^1) in ^2", escolhida, tipo))
            tarefa.class_name, tarefa["method"] = escolhida.split(".")
            for nome, (rotulo, itens) in self._quando.items():
                if nome not in CAMPOS_DO_TIPO[tipo]:
                    tarefa[nome] = None
                elif tarefa[nome] not in itens:
                    raise NucleoError(_t("The field ^1 is required", rotulo))
            with TTransaction.open(banco):
                tarefa.store()
        except Exception as erro:
            self._falhou(erro)
            self.on_change_type(param)
            return None
        self._avisar_gravado(tarefa)
        return tarefa


def _dois_digitos(numeros: Iterable[int]) -> dict[str, str]:
    return {f"{numero:02}": f"{numero:02}" for numero in numeros}


def _escolha(nome: str, itens: dict[str, str]) -> TCombo:
    campo = TCombo(nome)
    campo.add_items(itens)
    campo.enable_search()
    campo.set_size("100%")
    return campo
