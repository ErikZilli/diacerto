"""Lista com busca: guarda os filtros na sessão e carrega o datagrid com eles.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from nucleo.base.carga import CargaDaLista
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.permissao import exige_permissao_de
from nucleo.database import TCriteria, TExpression, TFilter
from nucleo.registry import TSession
from nucleo.util.chamada import chamar


@dataclass
class _Filtro:
    campo: str
    operador: str
    do_form: str
    transformador: Callable[[Any], Any] | None
    logico: str


class AdiantiStandardCollectionTrait(CargaDaLista):
    form: Any = None
    _filtros_do_form: list[_Filtro] | None = None
    _after_search_callback: Callable[..., Any] | None = None
    _metodos_que_carregam = ("on_reload", "on_search")

    def set_collection_object(self, object: Any) -> None:
        self.datagrid = object

    def enable_transaction_debug(self) -> None:
        """Mostra os comandos SQL na tela. Só em modo debug."""
        self._debug_mode = True

    def set_order_command(self, order_column: str, order_command: str) -> None:
        """Ordena por uma expressão SQL quando a tela pedir `order_column`."""
        self._order_commands = {**(self._order_commands or {}), order_column: order_command}

    def set_filter_field(self, filter_field: str) -> None:
        self.add_filter_field(filter_field)

    def set_operator(self, operator: str) -> None:
        """Operador do último filtro adicionado."""
        if self._filtros_do_form:
            self._filtros_do_form[-1].operador = operator

    def add_filter_field(
        self,
        filter_field: str,
        operator: str = "like",
        form_filter: str | None = None,
        filter_transformer: Callable[[Any], Any] | None = None,
        logic_operator: str = TExpression.AND_OPERATOR,
    ) -> None:
        """Liga uma coluna a um campo do formulário de busca (`form_filter`, se o nome for outro).

        O que `filter_transformer` devolve é sempre dado. Se precisar de SQL, ele devolve um TFilter pronto,
        e o texto digitado não pode ir parar dentro do SQL.
        """
        filtro = _Filtro(
            filter_field, operator, form_filter or filter_field, filter_transformer, logic_operator
        )
        self._filtros_do_form = [*(self._filtros_do_form or []), filtro]

    def set_after_load_callback(self, callback: Callable[..., Any]) -> None:
        """`callback(datagrid, {"count": n})`."""
        self._after_load_callback = callback

    def set_after_search_callback(self, callback: Callable[..., Any]) -> None:
        """`callback(datagrid, dados_da_busca)`."""
        self._after_search_callback = callback

    # --- filtros na sessão ---------------------------------------------------------------------------

    def _chave(self, nome: str) -> str:
        return f"{type(self).__name__}_{nome}"

    def _guardar_filtro(self, indice: int, filtro: _Filtro, objeto: TFilter | None, valor: Any) -> None:
        """Pela classe da página, que é a que vale, e pelo modelo, como na origem.

        Só pelo modelo, duas listas do mesmo modelo trocariam filtros uma com a outra.
        """
        modelo = self.active_record.__name__ if self.active_record else ""
        TSession.set_value(self._chave(f"filter_{indice}"), objeto)
        TSession.set_value(self._chave(f"filter_{indice}_field"), filtro.campo)
        TSession.set_value(f"{modelo}_filter_{filtro.do_form}", objeto)
        TSession.set_value(f"{modelo}_filter_{indice}", objeto)
        TSession.set_value(f"{modelo}_{filtro.do_form}", valor)

    @exige_permissao_de("on_reload")
    def on_search(self, param: Any = None) -> None:
        try:
            self._definicoes()
            dados = self.form.get_data()
            self.form.validate()
        except Exception as erro:
            AdiantiCoreApplication.mostrar_erro(erro)
            return
        quantos = 0
        for indice, filtro in enumerate(self._filtros_do_form or []):
            digitado = getattr(dados, filtro.do_form)
            if digitado in (None, "", [], False):
                self._guardar_filtro(indice, filtro, None, "")
                continue
            valor = filtro.transformador(digitado) if filtro.transformador else digitado
            if isinstance(valor, TFilter):
                self._guardar_filtro(indice, filtro, valor, digitado)
            else:
                if "like" in filtro.operador.lower():
                    valor = f"%{str(valor).replace(' ', '%')}%"
                # veio da pessoa, mesmo que transformado: nunca é lido como SQL
                objeto = TFilter(filtro.campo, filtro.operador, valor, literal=True)
                self._guardar_filtro(indice, filtro, objeto, digitado)
            quantos += 1
        self._guardar_dados(dados, quantos)
        self.form.set_data(dados)
        if self._after_search_callback is not None:
            chamar(self._after_search_callback, self.datagrid, dados)
        inicio = {"offset": 0, "first_page": 1}
        if (param or {}).get("static"):
            AdiantiCoreApplication.load_page(type(self).__name__, "on_reload", inicio)
        else:
            self.on_reload(inicio)

    def _guardar_dados(self, dados: Any, quantos: int) -> None:
        modelo = self.active_record.__name__ if self.active_record else ""
        TSession.set_value(f"{modelo}_filter_data", dados)
        TSession.set_value(self._chave("filter_data"), dados)
        TSession.set_value(self._chave("filter_counter"), quantos)

    def dados_da_busca(self) -> Any:
        """Última busca desta página, para preencher o formulário: `form.set_data(self.dados_da_busca())`."""
        return TSession.get_value(self._chave("filter_data"))

    def clear_filters(self) -> None:
        """Esvazia a busca, na tela e na sessão."""
        for indice, filtro in enumerate(self._filtros_do_form or []):
            self._guardar_filtro(indice, filtro, None, "")
        self._guardar_dados(None, 0)
        self.form.clear()

    def _filtros(self) -> TCriteria | None:
        criterio = TCriteria()
        for indice, filtro in enumerate(self._filtros_do_form or []):
            guardado = TSession.get_value(self._chave(f"filter_{indice}"))
            # se a página mudou de filtros com a sessão aberta, o antigo não serve mais
            campo = TSession.get_value(self._chave(f"filter_{indice}_field"))
            if guardado is not None and campo == filtro.campo:
                criterio.add(guardado, filtro.logico)
        return None if criterio.is_empty() else criterio
