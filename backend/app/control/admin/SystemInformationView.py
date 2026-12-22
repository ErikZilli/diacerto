"""Informações do servidor, só para administrador. Junta o `SystemPHPInfoView` da origem.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import os
import platform
import shutil
from importlib import metadata
from pathlib import Path
from typing import Any

from app.control.admin.so_administrador import TelaDeAdministrador
from app.control.lista import sim_ou_nao
from app.control.paineis import grade
from app.lib.util.ApplicationTranslator import _t
from app.service.system.SystemDatabaseInformationService import SystemDatabaseInformationService
from nucleo.core import AdiantiApplicationConfig
from nucleo.core.relogio import agora
from nucleo.database import TConnection, TTransaction
from nucleo.util.std_class import StdClass
from nucleo.widget.container import TPanelGroup
from nucleo.widget.datagrid import TDataGrid, TDataGridColumn
from nucleo.wrapper import BootstrapDatagridWrapper

# Lista do que aparece: caminho, nome da máquina, usuário, variável de ambiente e senha ficam de fora
_COMPONENTES = ("fastapi", "uvicorn", "cryptography", "psycopg", "nh3", "openpyxl", "reportlab")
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
        self.add(
            grade(
                [_quadro(_t("Server"), _servidor()), _quadro(_t("Databases"), _bancos())],
                [_quadro(_t("Settings"), _opcoes()), _quadro(_t("Components"), _componentes())],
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


def _servidor() -> dict[str, Any]:
    disco = shutil.disk_usage(Path.cwd())
    linhas = {
        _t("Operating system"): f"{platform.system()} {platform.release()} ({platform.machine()})",
        "Python": platform.python_version(),
        _t("Processors"): os.cpu_count(),
        _t("Free disk space"): f"{_gigas(disco.free)} / {_gigas(disco.total)}",
        _t("Server time"): agora().strftime("%d/%m/%Y %H:%M:%S %z"),
    }
    if memoria := _memoria():
        linhas[_t("Free memory")] = f"{_gigas(memoria[0])} / {_gigas(memoria[1])}"
    if hasattr(os, "getloadavg"):
        linhas[_t("Load average")] = " / ".join(f"{carga:.2f}" for carga in os.getloadavg())
    return linhas


def _memoria() -> tuple[int, int] | None:
    """(livre, total) em bytes. Só no Linux."""
    try:
        linhas = Path("/proc/meminfo").read_text("ascii").splitlines()
    except OSError:
        return None
    kilos = {nome: int(valor.split()[0]) for nome, _, valor in (linha.partition(":") for linha in linhas)}
    return kilos["MemAvailable"] * 1024, kilos["MemTotal"] * 1024


def _gigas(quantos: int) -> str:
    return f"{quantos / 1024**3:.1f}".replace(".", ",") + " GB"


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
