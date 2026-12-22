"""Partes que a lista e o formulário com lista dividem: carregar o datagrid e excluir."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from nucleo.base.adianti_standard_control_trait import AdiantiStandardControlTrait, exigir_chave
from nucleo.control.taction import TAction
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.contexto import requisicao_atual
from nucleo.core.excecoes import NucleoError
from nucleo.core.permissao import exige_permissao_de, metodo_web
from nucleo.database import TCriteria, TRepository, TTransaction
from nucleo.util.chamada import chamar
from nucleo.widget.dialog import TMessage, TQuestion, TToast

_t = AdiantiCoreTranslator.translate


class CargaDaLista(AdiantiStandardControlTrait):
    datagrid: Any = None
    page_navigation: Any = None
    _metodo_de_abertura = "on_reload"
    _loaded = False
    _limit: int | None = None
    _order: str | None = None
    _direction = "asc"
    _order_commands: dict[str, str] | None = None
    _transform_callback: Callable[..., Any] | None = None
    _after_load_callback: Callable[..., Any] | None = None
    _debug_mode = False
    _use_toast = False
    _metodos_que_carregam: tuple[str, ...] = ("on_reload",)

    def set_limit(self, limit: int) -> None:
        """Registros por página. Padrão 10; 0 traz todos."""
        self._limit = limit

    def set_default_order(self, order: str, direction: str = "asc") -> None:
        self._order, self._direction = order, direction

    def set_transformer(self, callback: Callable[..., Any]) -> None:
        """`callback(objetos, param)`, chamado antes de preencher o datagrid."""
        self._transform_callback = callback

    def set_use_toast(self, bool: bool) -> None:
        """Avisa com TToast em vez de TMessage."""
        self._use_toast = bool

    def _avisar(self, mensagem: str, acao: TAction | None = None) -> None:
        if self._use_toast:
            TToast.show("success", mensagem)
            if acao is not None:
                AdiantiCoreApplication.load_action(acao)
        else:
            TMessage("info", mensagem, acao)

    def _filtros(self) -> TCriteria | None:
        """Filtros a mais, vindos da busca."""
        return None

    def _ordens_aceitas(self) -> set[str | None]:
        """A ordem padrão, as colunas visíveis e o que a página pôs no título delas.

        Ordenar por uma coluna escondida revelaria o valor dela pela posição das linhas.
        """
        colunas: list[Any] = getattr(self.datagrid, "get_columns", list)()
        acoes = [coluna.get_action() for coluna in colunas]
        return {
            self._order,
            *(coluna.get_name() for coluna in colunas if coluna.is_visible()),
            *(acao.get_parameters().get("order") for acao in acoes if acao is not None),
        }

    @metodo_web
    def on_reload(self, param: Any = None) -> list[Any] | None:
        """Carrega o datagrid com a página, a ordem e os filtros pedidos."""
        if self.datagrid is None:
            return None
        param = param or {}
        try:
            banco, modelo = self._definicoes()
            with TTransaction.open(banco):
                if self._debug_mode:
                    TTransaction.dump()
                limite = 10 if self._limit is None else max(self._limit, 0) or None
                criterio = self._criteria.clone() if self._criteria is not None else TCriteria()
                if self._order:
                    criterio.set_property("order", self._order)
                    criterio.set_property("direction", self._direction)
                pedida = str(param.get("order") or "")
                comando = (self._order_commands or {}).get(pedida)
                if pedida and not comando and pedida not in self._ordens_aceitas():
                    raise NucleoError(f"{_t('Invalid name')}: {pedida}")
                criterio.set_properties({**param, "order": None} if comando else param)
                if comando:
                    criterio.set_property("order", comando)
                if limite is None:
                    criterio.set_property("offset", 0)
                criterio.set_property("limit", limite)
                filtros = self._filtros()
                if filtros is not None:
                    criterio.add(filtros)

                repositorio = TRepository(modelo)
                objetos = repositorio.load(criterio, False)
                if self._transform_callback is not None:
                    chamar(self._transform_callback, objetos, param)
                self.datagrid.clear()
                for objeto in objetos:
                    self.datagrid.add_item(objeto)
                criterio.reset_properties()
                quantos = repositorio.count(criterio)
                if self.page_navigation is not None:
                    self.page_navigation.set_count(quantos)
                    self.page_navigation.set_properties(param)
                    self.page_navigation.set_limit(limite)
                if self._after_load_callback is not None:
                    chamar(self._after_load_callback, self.datagrid, {"count": quantos})
            self._loaded = True
            return objetos
        except Exception as erro:
            AdiantiCoreApplication.mostrar_erro(erro)
            return None

    def show(self, param: Any = None) -> dict[str, Any] | None:
        metodo = requisicao_atual().params.get("method")
        if not self._loaded and metodo not in self._metodos_que_carregam:
            self.on_reload(param)
        return super().show(param)  # type: ignore[misc]


class ExclusaoDaLista(CargaDaLista):
    @metodo_web
    def on_delete(self, param: Any = None) -> None:
        """Pergunta antes de excluir."""
        acao = TAction([self, "delete"])
        acao.set_parameters(param)
        acao.set_post()  # grava: não pode virar endereço
        TQuestion(_t("Do you really want to delete ?"), acao, label_yes=_t("Delete"))

    @exige_permissao_de("on_delete")
    def delete(self, param: Any = None) -> None:
        try:
            banco, modelo = self._definicoes()
            chave = exigir_chave(param)
            with TTransaction.open(banco):
                self._conferir_criterio(modelo, chave)
                modelo(chave, False).delete()
            self._recarregar(param)
            self._avisar(_t("Record deleted"))
        except Exception as erro:
            AdiantiCoreApplication.mostrar_erro(erro)

    def _recarregar(self, param: Any) -> None:
        """Depois de gravar: chamada estática não devolve página, então pede para a tela se atualizar."""
        if requisicao_atual().params.get("static"):
            AdiantiCoreApplication.reload()
        else:
            self.on_reload(param)
