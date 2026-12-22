"""Janela de busca: escolhe um registro e devolve a chave e a descrição para o formulário de trás.

Banco, modelo e critério vêm do servidor em um parâmetro assinado (`assinar_busca`). A origem aceita
esses nomes direto do navegador em `onSelect`, o que deixa ler qualquer tabela.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from nucleo.control.taction import TAction
from nucleo.control.twindow import TWindow
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.assinatura import abrir, assinar
from nucleo.core.excecoes import NucleoError
from nucleo.core.permissao import metodo_web
from nucleo.database import TCriteria, TFilter, TRepository, TTransaction
from nucleo.database.trecord import resolver_classe
from nucleo.registry import TSession
from nucleo.util.std_class import StdClass, ler_propriedade, to_text
from nucleo.widget.container import TPanelGroup
from nucleo.widget.datagrid import TDataGrid, TDataGridAction, TDataGridColumn, TPageNavigation
from nucleo.widget.form import TEntry, TForm, TLabel
from nucleo.wrapper import BootstrapDatagridWrapper, BootstrapFormBuilder

_t = AdiantiCoreTranslator.translate
_CAMPOS = (
    "database",
    "model",
    "display_field",
    "receive_key",
    "receive_field",
    "parent",
    "operator",
    "mask",
    "label",
    "criteria",
)


class TStandardSeek(TWindow):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_title(_t("Search record"))
        self.set_size(0.7, None)
        self.remove_padding()
        self._items: list[Any] = []
        self._rotulo = ""

        self.form = BootstrapFormBuilder("form_standard_seek")
        busca = TEntry("display_field")
        busca.set_value(TSession.get_value("tstandardseek_display_value"))
        self.form.add_fields([TLabel(_t("Search"))], [busca])
        self.form.add_action(_t("Search"), TAction([self, "on_search"]), "fa:search blue", "busca")

        self.datagrid = BootstrapDatagridWrapper(TDataGrid())
        self.page_navigation = TPageNavigation()
        self.page_navigation.set_action(TAction([self, "on_reload"]))
        self.add(self.form, TPanelGroup.pack(None, self.datagrid, self.page_navigation))

    @staticmethod
    def assinar_busca(
        database: str,
        model: str,
        display_field: str,
        receive_key: str,
        receive_field: str,
        parent: str,
        operator: str = "like",
        mask: str | None = None,
        label: str | None = None,
        criteria: TCriteria | None = None,
    ) -> str:
        """Parâmetro `signed` para as ações `on_setup` e `on_select`.

        `parent` é o formulário que recebe os valores nos campos `receive_key` e `receive_field`.
        """
        recebidos = locals()
        return assinar({nome: recebidos[nome] for nome in _CAMPOS}, "TStandardSeek", "on_setup")

    @staticmethod
    def _configuracao() -> dict[str, Any]:
        """Abre de novo a cada pedido: confere prazo, unidade e permissão da página de origem, e o critério
        nunca é o objeto do pedido anterior."""
        guardada = TSession.get_value("standard_seek")
        if not guardada:
            raise NucleoError(_t("Your session has expired"))
        return abrir(guardada, "TStandardSeek", "on_setup")

    @metodo_web
    def on_setup(self, param: Any = None) -> None:
        """Abre a busca com os dados assinados."""
        assinado = (param or {}).get("signed")
        abrir(assinado, "TStandardSeek", "on_setup")
        TSession.set_value("standard_seek", assinado)
        TSession.set_value("tstandardseek_filter", None)
        TSession.set_value("tstandardseek_display_value", None)
        self.form.clear()
        self.on_reload()

    @metodo_web
    def on_search(self, param: Any = None) -> None:
        dados = self.form.get_data()
        digitado = to_text(dados.display_field)
        filtro = None
        if digitado:
            configuracao = self._configuracao()
            campo, operador = configuracao["display_field"], configuracao["operator"] or "like"
            filtro = TFilter(campo, operador, f"%{digitado}%", literal=True)
        TSession.set_value("tstandardseek_filter", filtro)
        TSession.set_value("tstandardseek_display_value", digitado)
        self.form.set_data(dados)
        self.on_reload({"offset": 0, "first_page": 1})

    @metodo_web
    def on_reload(self, param: Any = None) -> None:
        param = dict(param or {})
        try:
            configuracao = self._configuracao()
            self._rotulo = configuracao["label"] or ""
            modelo = resolver_classe(configuracao["model"])
            chave, descricao = modelo.get_primary_key(), configuracao["display_field"]
            with TTransaction.open(configuracao["database"]):
                criterio = configuracao["criteria"] or TCriteria()
                if not param.get("order") and not criterio.get_property("order"):
                    param["order"], param["direction"] = chave, "asc"
                # só dá para ordenar pelas duas colunas da tela
                param["order"] = {"id": chave, "display_field": descricao, chave: chave}.get(
                    param.get("order")
                )
                criterio.set_properties(param)
                criterio.set_property("limit", 10)
                filtro = TSession.get_value("tstandardseek_filter")
                if filtro is not None:
                    criterio.add(filtro)
                repositorio = TRepository(modelo)
                self._items = [
                    StdClass(
                        id=objeto.get_primary_key_value(),
                        display_field=_descrever(objeto, descricao, configuracao["mask"]),
                    )
                    for objeto in repositorio.load(criterio, False)
                ]
                criterio.reset_properties()
                self.page_navigation.set_count(repositorio.count(criterio))
                self.page_navigation.set_properties(param)
                self.page_navigation.set_limit(10)
        except Exception as erro:
            AdiantiCoreApplication.mostrar_erro(erro)

    def render(self) -> None:
        """Colunas do datagrid. O título da descrição só é conhecido depois do on_setup."""
        rotulo = self._rotulo
        for nome, titulo, lado, largura in (
            ("id", "Id", "center", 50),
            ("display_field", rotulo, "left", None),
        ):
            coluna = TDataGridColumn(nome, titulo, lado, largura)
            coluna.set_action(TAction([self, "on_reload"], {"order": nome}))
            self.datagrid.add_column(coluna)
        acao = TDataGridAction([self, "on_select"])
        acao.set_field("id")
        acao.set_use_button(True)
        self.datagrid.add_action(acao, "", "far:hand-pointer green")

    def fill(self) -> None:
        self.datagrid.clear()
        self.datagrid.add_items(self._items)

    @staticmethod
    @metodo_web
    def on_select(param: Any) -> None:
        """Preenche o formulário de trás e fecha a janela. Registro que não existe limpa os campos.

        Aceita `signed` para procurar pelo código digitado, sem abrir a janela.
        """
        if param.get("signed"):
            configuracao = abrir(param["signed"], "TStandardSeek", "on_setup")
        else:
            configuracao = TStandardSeek._configuracao()
        valores = {configuracao["receive_key"]: "", configuracao["receive_field"]: ""}
        # do TSeekButton vem o formulário, e o código está no próprio campo
        chave = param.get("key", param.get(param.get("_field_name", "")))
        try:
            objeto = None
            if chave not in (None, ""):
                with TTransaction.open(configuracao["database"]):
                    modelo = resolver_classe(configuracao["model"])
                    # passa pelo critério: não serve para ler registro que a busca não mostraria
                    criterio = configuracao["criteria"] or TCriteria()
                    criterio.reset_properties()
                    criterio.add(TFilter(modelo.get_primary_key(), "=", chave, literal=True))
                    achados = TRepository(modelo).load(criterio)
                    if achados:
                        objeto = achados[0]
                        valores = {
                            configuracao["receive_key"]: objeto.get_primary_key_value(),
                            configuracao["receive_field"]: _descrever(
                                objeto, configuracao["display_field"], configuracao["mask"]
                            ),
                        }
        except Exception as erro:
            AdiantiCoreApplication.mostrar_erro(erro)
        TForm.send_data(configuracao["parent"], valores)
        if objeto is not None and not param.get("signed"):
            TWindow.close_window("TStandardSeek")

    def show(self, param: Any = None) -> dict[str, Any] | None:
        self.set_is_wrapped(True)
        self.run()
        self.render()
        self.fill()
        return super().show(param)


def _descrever(objeto: Any, campo: str, mascara: str | None) -> Any:
    return objeto.render(mascara) if mascara else ler_propriedade(objeto, campo)
