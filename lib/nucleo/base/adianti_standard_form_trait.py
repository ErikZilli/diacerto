"""Formulário de cadastro: gravar, limpar e editar.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from nucleo.base.adianti_standard_control_trait import AdiantiStandardControlTrait
from nucleo.control.taction import TAction
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.contexto import requisicao_atual
from nucleo.core.permissao import metodo_web
from nucleo.database import TTransaction
from nucleo.util.chamada import chamar
from nucleo.widget.dialog import TMessage, TToast
from nucleo.widget.form import TForm

_t = AdiantiCoreTranslator.translate


class AdiantiStandardFormTrait(AdiantiStandardControlTrait):
    form: Any = None
    _after_save_action: TAction | None = None
    _after_save_callback: Callable[..., Any] | None = None
    _use_messages = True
    _use_toast = False
    _manter_tela = True

    def set_after_save_action(self, action: TAction) -> None:
        self._after_save_action = action

    def set_after_save_callback(self, callback: Callable[..., Any]) -> None:
        """`callback(objeto, dados_do_form)`, dentro da transação: um erro nele desfaz a gravação."""
        self._after_save_callback = callback

    def set_use_messages(self, bool: bool) -> None:
        self._use_messages = bool

    def set_use_toast(self, bool: bool) -> None:
        self._use_toast = bool

    @metodo_web
    def on_save(self, param: Any = None) -> Any:
        try:
            banco, modelo = self._definicoes()
            with TTransaction.open(banco):
                objeto = self.form.get_data(modelo)
                self.form.validate()
                chave = objeto.get_primary_key_value()
                if self._criteria is not None and modelo().exists(chave):
                    self._conferir_criterio(modelo, chave)
                objeto.store()
                if self._after_save_callback is not None:
                    chamar(self._after_save_callback, objeto, self.form.get_data())
                self.form.set_data(objeto)
        except Exception as erro:
            self._falhou(erro)
            return None
        self._avisar_gravado(objeto)
        return objeto

    def _avisar_gravado(self, objeto: Any) -> None:
        if self._use_messages and not self._use_toast:
            TMessage("info", _t("Record saved"), self._after_save_action)
            return
        if self._use_messages:
            TToast.show("success", _t("Record saved"))
        if self._after_save_action is not None:
            if self._manter_tela:
                # Redesenhar a tela que vai sair tiraria do histórico do navegador o endereço do registro.
                # A chave vai para o campo porque a ação pode só abrir uma janela por cima.
                chave = objeto.get_primary_key()
                if self.form.get_field(chave) is not None:
                    TForm.send_data(self.form.get_name(), {chave: objeto.get_primary_key_value()})
                requisicao_atual().manter_tela = True
            AdiantiCoreApplication.load_action(self._after_save_action)

    def _falhou(self, erro: Exception) -> None:
        """Mantém na tela o que foi digitado."""
        if self.form is not None:
            self.form.set_data(self.form.get_data())
        AdiantiCoreApplication.mostrar_erro(erro)

    @metodo_web
    def on_clear(self, param: Any = None) -> None:
        self.form.clear(True)

    @metodo_web
    def on_edit(self, param: Any = None) -> Any:
        """Preenche o formulário com o registro de `key`. Sem `key`, começa um novo."""
        chave = (param or {}).get("key")
        if chave in (None, ""):
            self.form.clear(True)
            return None
        try:
            banco, modelo = self._definicoes()
            with TTransaction.open(banco):
                self._conferir_criterio(modelo, chave)
                objeto = modelo(chave)
                self.form.set_data(objeto)
            return objeto
        except Exception as erro:
            AdiantiCoreApplication.mostrar_erro(erro)
            return None
