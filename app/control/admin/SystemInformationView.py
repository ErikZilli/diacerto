"""Informações do servidor, só para administrador. Junta o `SystemPHPInfoView` da origem.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import os
import platform
from collections.abc import Callable, Iterable
from importlib import metadata
from typing import Any

from app.lib.control.admin.so_administrador import TelaDeAdministrador
from app.lib.control.lista import sim_ou_nao
from app.lib.control.paineis import grade
from app.lib.util.ApplicationTranslator import _t
from app.service.system.SystemDatabaseInformationService import SystemDatabaseInformationService
from app.service.system.SystemServerInformationService import SystemServerInformationService as Servidor
from nucleo.core import AdiantiApplicationConfig
from nucleo.core.relogio import agora
from nucleo.database import TConnection, TTransaction
from nucleo.util.std_class import StdClass
from nucleo.widget.base import TElement
from nucleo.widget.chart import TPieChart
from nucleo.widget.container import TPanelGroup
from nucleo.widget.datagrid import TDataGrid, TDataGridColumn
from nucleo.widget.util import TProgressBar
from nucleo.wrapper import BootstrapDatagridWrapper

# Lista do que aparece. Pasta do sistema, nome da máquina, usuário, endereço de rede, variável de ambiente e
# senha ficam de fora. Dos discos sai o ponto de montagem, como na origem: diz qual deles está enchendo
_COMPONENTES = ("fastapi", "uvicorn", "cryptography", "psycopg", "nh3", "openpyxl", "reportlab")
_SOME_NO_CELULAR = ("vendor", "mount", "filesystem", "type", "speed")
_OPCOES = {
    "general": {
        "debug": "Debug mode",
        "secure_cookie": "Cookie only over HTTPS",
        "public_view": "Public pages",
        "request_log": "Request Log",
        "concurrent_sessions": "Concurrent sessions",
    },
    "permission": {"user_register": "User registration", "reset_password": "Reset password"},
}


class SystemInformationView(TelaDeAdministrador):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title(_t("Server information"))
        processadores = Servidor.get_processors()
        self.add(
            grade(
                [_memoria(), _uso_do_processador(processadores)],
                [_processadores(processadores)],
                [_discos()],
                [_rede()],
                [_quadro(_t("Server"), _servidor()), _quadro(_t("Databases"), _bancos())],
                [_quadro(_t("Settings"), _opcoes()), _quadro(_t("Components"), _componentes())],
                *_temperaturas(),
            )
        )


def _quadro(titulo: str, linhas: dict[str, Any]) -> TPanelGroup:
    lista = BootstrapDatagridWrapper(TDataGrid())
    lista.add_column(TDataGridColumn("name", _t("Name"), "left", "50%"))
    lista.add_column(TDataGridColumn("value", _t("Value"), "left", "50%")).set_transformer(_valor)
    lista.add_items([StdClass(name=nome, value=valor) for nome, valor in linhas.items()])
    return TPanelGroup.pack(titulo, lista)


def _valor(valor: Any) -> Any:
    return sim_ou_nao(valor) if isinstance(valor, bool) else valor


def _tabela(
    titulo: str,
    linhas: Iterable[dict[str, Any]],
    *colunas: tuple[str, str, str, str, Callable[..., Any] | None],
) -> TPanelGroup:
    """Coluna: nome, título, alinhamento, largura e função que desenha o valor."""
    lista = BootstrapDatagridWrapper(TDataGrid())
    for nome, rotulo, lado, largura, desenhar in colunas:
        coluna = lista.add_column(TDataGridColumn(nome, _t(rotulo), lado, largura))
        if desenhar:
            coluna.set_transformer(desenhar)
        if nome in _SOME_NO_CELULAR:
            coluna.enable_auto_hide(820)
    lista.add_items([StdClass(linha) for linha in linhas])
    return TPanelGroup.pack(titulo, lista)


def _barra(percentual: float) -> TProgressBar:
    """As faixas de cor são as da origem."""
    barra = TProgressBar()
    barra.set_value(round(percentual))
    barra.set_label(_t("Percentage used"))
    faixas = ((30, "success"), (50, "info"), (85, "warning"))
    barra.set_class(next((cor for ate, cor in faixas if round(percentual) <= ate), "danger"))
    return barra


def _usado_de_total(linha: dict[str, Any]) -> dict[str, Any]:
    return {**linha, "use": f"{tamanho(linha['used'])} / {tamanho(linha['total'])}"}


def _memoria() -> TPanelGroup:
    return _tabela(
        _t("Memory"),
        map(_usado_de_total, Servidor.get_memory()),
        ("name", "Type", "left", "15%", None),
        ("use", "In use / total", "center", "30%", None),
        ("free", "Free", "center", "20%", tamanho),
        ("percent", "Percentage used", "center", "35%", _barra),
    )


def _uso_do_processador(processadores: list[dict[str, Any]]) -> TPieChart:
    uso = round(sum(p["percent"] for p in processadores) / max(len(processadores), 1))
    circulo = TPieChart()
    circulo.set_title(_t("CPU usage"))
    circulo.set_height(150)
    circulo.set_numeric_mask(0, ",", ".")
    circulo.set_colors(["#2b6cd0", "#c3cad3"])
    circulo.enable_donut()
    circulo.set_center(f"{uso}%", _t("In use"))
    circulo.add_slice(_t("In use"), uso)
    circulo.add_slice(_t("Free"), 100 - uso)
    return circulo


def _processadores(processadores: list[dict[str, Any]]) -> TPanelGroup:
    return _tabela(
        _t("Processors"),
        processadores,
        ("vendor", "Vendor", "left", "20%", None),
        ("model", "Model", "left", "35%", None),
        ("frequency", "Frequency", "center", "15%", _frequencia),
        ("percent", "Percentage used", "center", "30%", _barra),
    )


def _discos() -> TPanelGroup:
    return _tabela(
        _t("Disks"),
        map(_usado_de_total, Servidor.get_disks()),
        ("name", "Device", "left", "15%", None),
        ("mount", "Mount point", "left", "15%", None),
        ("filesystem", "File system", "left", "10%", None),
        ("use", "In use / total", "center", "20%", None),
        ("free", "Free", "center", "15%", tamanho),
        ("percent", "Percentage used", "center", "25%", _barra),
    )


def _rede() -> TPanelGroup:
    return _tabela(
        _t("Network cards"),
        Servidor.get_network(),
        ("name", "Name", "left", "30%", None),
        ("type", "Type", "left", "15%", None),
        ("speed", "Speed", "center", "15%", lambda valor: f"{valor} Mb/s" if valor else "-"),
        ("sent", "Data sent", "center", "15%", tamanho),
        ("received", "Data received", "center", "15%", tamanho),
        ("status", "Status", "center", "10%", _ligada),
    )


def _temperaturas() -> list[list[TPanelGroup]]:
    """Uma linha com a tabela, ou nada: o Windows não informa."""
    medidas = Servidor.get_temperatures()
    if not medidas:
        return []
    return [
        [
            _tabela(
                _t("Temperatures"),
                medidas,
                ("name", "Name", "left", "70%", None),
                ("value", "Temperature", "center", "30%", lambda graus: f"{graus:.0f} °C"),
            )
        ]
    ]


def _ligada(situacao: str) -> TElement:
    texto, cor = (_t("Connected"), "success") if situacao == "up" else (_t("Disconnected"), "danger")
    return TElement.tag("span", texto, {"class": f"label label-{cor}"})


def _frequencia(mhz: float | None) -> str:
    if not mhz:
        return "-"
    return f"{mhz:.0f} MHz" if mhz < 1000 else f"{mhz / 1000:.2f}".replace(".", ",") + " GHz"


def tamanho(quantos: float | None) -> str:
    """Bytes na maior unidade que couber: `1,5 GB`."""
    if quantos is None:
        return "-"
    unidade, *maiores = ("B", "KB", "MB", "GB", "TB")
    while quantos >= 1024 and maiores:
        quantos, unidade = quantos / 1024, maiores.pop(0)
    return f"{quantos:.{0 if unidade == 'B' else 1}f}".replace(".", ",") + f" {unidade}"


def _tempo_ligado() -> str:
    ligado = Servidor.get_uptime()
    horas, resto = divmod(ligado.seconds, 3600)
    return _t("^1 day(s), ^2 h ^3 min", ligado.days, horas, resto // 60)


def _servidor() -> dict[str, Any]:
    linhas = {
        _t("Operating system"): f"{platform.system()} {platform.release()} ({platform.machine()})",
        "Python": platform.python_version(),
        _t("Processors"): os.cpu_count(),
        _t("Uptime"): _tempo_ligado(),
        _t("Processes"): Servidor.get_process_count(),
        _t("Web server"): Servidor.get_web_server() or "-",
        _t("Server time"): agora().strftime("%d/%m/%Y %H:%M:%S %z"),
    }
    if hasattr(os, "getloadavg"):
        linhas[_t("Load average")] = " / ".join(f"{carga:.2f}" for carga in os.getloadavg())
    return linhas


def _bancos() -> dict[str, Any]:
    linhas = {}
    for nome in SystemDatabaseInformationService.get_databases():
        try:
            with TTransaction.open(nome) as conn:
                pgsql = conn.driver == "pgsql"
                sql = "SHOW server_version" if pgsql else "SELECT sqlite_version()"
                linhas[nome] = f"{'PostgreSQL' if pgsql else 'SQLite'} {conn.query(sql).fetch_column()}"
        except Exception:  # o erro do driver traz o endereço e o usuário do banco
            linhas[nome] = _t("No connection")
    return linhas


def _opcoes() -> dict[str, Any]:
    config = AdiantiApplicationConfig.get()
    linhas: dict[str, Any] = {
        _t(rotulo): str(config.get(secao, {}).get(nome)) == "1"
        for secao, opcoes in _OPCOES.items()
        for nome, rotulo in opcoes.items()
    }
    bancos = SystemDatabaseInformationService.get_databases()
    com_log = [nome for nome in bancos if (TConnection.get_database_info(nome) or {}).get("slog")]
    linhas[_t("SQL Log")] = ", ".join(com_log) or False
    return linhas


def _componentes() -> dict[str, Any]:
    linhas = {}
    for nome in _COMPONENTES:
        try:
            linhas[nome] = metadata.version(nome)
        except metadata.PackageNotFoundError:
            linhas[nome] = _t("Not installed")
    return linhas
