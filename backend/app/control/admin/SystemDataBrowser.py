"""Dados do banco: vê, busca e ordena as linhas de uma tabela. Não grava nada, só para administrador.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.control.admin.so_administrador import TelaDeAdministrador
from app.lib.util.ApplicationTranslator import _t
from app.service.system.SystemDatabaseInformationService import SystemDatabaseInformationService
from nucleo.control import TAction
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.excecoes import NucleoError
from nucleo.core.sigilo import nome_secreto
from nucleo.database import TTransaction
from nucleo.util.std_class import StdClass
from nucleo.validator import TRequiredValidator
from nucleo.widget.container import TPanelGroup
from nucleo.widget.datagrid import TDataGrid, TDataGridColumn, TPageNavigation
from nucleo.widget.dialog import TAlert
from nucleo.widget.form import TCombo, TEntry, TLabel
from nucleo.wrapper import BootstrapDatagridWrapper, BootstrapFormBuilder

LIMITE = 10
_MAIOR_PAGINA = 1_000_000
_MAIOR_TEXTO = 200
# segredo que o nome da coluna não conta: a senha do SMTP fica em `value`
_SECRETAS = {("system_preference", "value"), ("system_users", "session_hash")}


class SystemDataBrowser(TelaDeAdministrador):
    """A tabela, a coluna e a ordem só valem se o banco disser que existem: o nome vai dentro do SQL."""

    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title(_t("Database data"))
        self._tabelas = {
            f"{banco}.{tabela}": (banco, tabela)
            for banco in SystemDatabaseInformationService.get_databases()
            for tabela in SystemDatabaseInformationService.get_database_tables(banco)
        }
        self._form = BootstrapFormBuilder("form_data_browser")
        tabela, busca = TCombo("table"), TEntry("search")
        tabela.add_items({nome: nome for nome in self._tabelas})
        tabela.enable_search()
        tabela.add_validation(_t("Table"), TRequiredValidator())
        for campo in (tabela, busca):
            campo.set_size("100%")
        self._form.add_fields([TLabel(_t("Table"))], [tabela])
        self._form.add_fields([TLabel(_t("Search"))], [busca])
        abrir = self._form.add_action(_t("Open"), TAction([self, "on_search"], {"static": "1"}), "fas:search")
        abrir.add_style_class("btn-primary")
        self.add(self._form)

    def on_search(self, param: Any = None) -> None:
        self._form.validate()
        dados = self._form.get_data()
        pedido = {"table": dados.table, "search": dados.search or ""}
        AdiantiCoreApplication.load_page("SystemDataBrowser", "on_reload", pedido)

    def on_reload(self, param: Any = None) -> None:
        pedido = param or {}
        nome, busca = pedido.get("table"), str(pedido.get("search") or "").strip()
        if not nome:
            return
        if not isinstance(nome, str) or nome not in self._tabelas:
            raise NucleoError(_t("Invalid parameter (^1) in ^2", str(nome), "table"))
        banco, tabela = self._tabelas[nome]
        colunas = SystemDatabaseInformationService.get_table_columns(banco, tabela)
        visiveis = [c for c in colunas if not nome_secreto(c) and (tabela, c) not in _SECRETAS]
        ordem = pedido.get("order") or next(iter(visiveis), None)
        # buscar ou ordenar por uma coluna secreta também contaria o que ela guarda
        if ordem is not None and ordem not in visiveis:
            raise NucleoError(_t("Invalid parameter (^1) in ^2", str(ordem), "order"))
        direcao = "desc" if pedido.get("direction") == "desc" else "asc"

        navegacao = TPageNavigation()
        navegacao.set_action(TAction([self, "on_reload"], {"table": nome, "search": busca}))
        navegacao.set_limit(LIMITE)
        navegacao.set_page(pedido.get("page"))
        pagina = min(navegacao.get_page(), _MAIOR_PAGINA)
        navegacao.set_page(pagina)
        navegacao.set_order(ordem)
        navegacao.set_direction(direcao)
        with TTransaction.open(banco) as conn:
            onde, valores = _onde(visiveis, busca)
            origem = f"FROM {_citar(tabela)}{onde}"
            navegacao.set_count(conn.prepare(f"SELECT count(*) {origem}").execute(valores).fetch_column())
            em_ordem = f" ORDER BY {_citar(ordem)} {direcao}" if ordem else ""
            sql = f"SELECT * {origem}{em_ordem} LIMIT {LIMITE} OFFSET {(pagina - 1) * LIMITE}"
            linhas = conn.prepare(sql).execute(valores).fetch_all()

        self._form.set_data(StdClass(table=nome, search=busca))
        lista = BootstrapDatagridWrapper(TDataGrid())
        for coluna in colunas:
            titulo = TDataGridColumn(coluna, coluna)
            if coluna in visiveis:
                parametros = {"table": nome, "search": busca, "order": coluna}
                titulo.set_action(TAction([self, "on_reload"], parametros))
            lista.add_column(titulo)
        for linha in linhas:
            lista.add_item(StdClass(**{c: _mostrar(linha[c], c in visiveis) for c in colunas}))
        painel = TPanelGroup(nome)
        painel.add(lista if linhas else TAlert("info", _t("No records found"), False))
        painel.add_footer(navegacao)
        self.add(painel)


def _citar(nome: str) -> str:
    return '"' + nome.replace('"', '""') + '"'


def _onde(colunas: list[str], busca: str) -> tuple[str, list[str]]:
    if not busca:
        return "", []
    if not colunas:
        return " WHERE 1 = 0", []
    procurado = busca.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    partes = [f"LOWER(CAST({_citar(c)} AS varchar)) LIKE LOWER(?) ESCAPE '\\'" for c in colunas]
    return f" WHERE {' OR '.join(partes)}", [f"%{procurado}%"] * len(colunas)


def _mostrar(valor: Any, visivel: bool) -> str:
    if valor is None:
        return ""
    if not visivel:
        return "[REDACTED]"
    if isinstance(valor, bytes | memoryview):
        return f"[{len(valor)} bytes]"
    texto = str(valor)
    return texto if len(texto) <= _MAIOR_TEXTO else f"{texto[:_MAIOR_TEXTO]}..."
