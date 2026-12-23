"""Medidas do servidor: memória, processadores, discos, rede, temperaturas e processos.

A origem usa a biblioteca Linfo; aqui é o psutil. Endereço de rede (IP e MAC), nome da máquina, usuário e
lista de processos ficam de fora: a tela mede o servidor, não descreve como entrar nele.

Escrito por Erik Zilli em 2026.
"""

from __future__ import annotations

import os
import platform
import re
import sys
from datetime import timedelta
from importlib import metadata
from pathlib import Path
from typing import Any

import psutil

_MEDINDO = 0.2  # segundos: o uso do processador é a diferença entre dois momentos
_LIGADA, _DESLIGADA = "up", "down"

# No Linux a placa USB se chama `enx` e o endereço físico dela
_MAC = re.compile(r"[0-9a-f](?:[:_-]?[0-9a-f]){11,}", re.IGNORECASE)


class SystemServerInformationService:
    """O que o sistema operacional não informa vem vazio, sem erro."""

    @staticmethod
    def get_memory() -> list[dict[str, Any]]:
        """RAM e swap, em bytes. Sem swap, só a RAM."""
        ram, swap = psutil.virtual_memory(), psutil.swap_memory()
        linhas = [_uso("RAM", ram.total - ram.available, ram.total)]
        return linhas + ([_uso("Swap", swap.used, swap.total)] if swap.total else [])

    @staticmethod
    def get_processors() -> list[dict[str, Any]]:
        """Um por núcleo lógico: fabricante, modelo, frequência em MHz e uso em %."""
        usos = psutil.cpu_percent(interval=_MEDINDO, percpu=True)
        try:
            frequencias = psutil.cpu_freq(percpu=True) or []
        except (OSError, NotImplementedError, RuntimeError):
            frequencias = []
        fabricante, modelo = _modelo_do_processador()
        geral = frequencias[0].current if frequencias else None
        return [
            {
                "vendor": fabricante,
                "model": modelo,
                "frequency": frequencias[i].current if i < len(frequencias) else geral,
                "percent": uso,
            }
            for i, uso in enumerate(usos)
        ]

    @staticmethod
    def get_disks() -> list[dict[str, Any]]:
        """Cada disco uma vez, no primeiro ponto de montagem. O que não abre (leitor vazio) não aparece."""
        discos: dict[str, dict[str, Any]] = {}
        for parte in psutil.disk_partitions():
            if parte.device in discos:
                continue
            try:
                uso = psutil.disk_usage(parte.mountpoint)
            except OSError:
                continue
            if uso.total:
                discos[parte.device] = {
                    **_uso(parte.device, uso.used, uso.total),
                    "mount": parte.mountpoint,
                    "filesystem": parte.fstype,
                    "free": uso.free,
                }
        return list(discos.values())

    @staticmethod
    def get_network() -> list[dict[str, Any]]:
        """Placas: velocidade em Mb/s, e bytes enviados e recebidos desde que o servidor ligou."""
        estados, trafego = psutil.net_if_stats(), psutil.net_io_counters(pernic=True)
        return [
            {
                "name": _MAC.sub("...", nome),
                "type": "Loopback" if _local(nome) else _tipo_da_placa(nome),
                "speed": estado.speed or None,
                "sent": trafego[nome].bytes_sent if nome in trafego else None,
                "received": trafego[nome].bytes_recv if nome in trafego else None,
                "status": _LIGADA if estado.isup else _DESLIGADA,
            }
            for nome, estado in estados.items()
        ]

    @staticmethod
    def get_temperatures() -> list[dict[str, Any]]:
        """Em graus Celsius. O Windows não informa."""
        ler = getattr(psutil, "sensors_temperatures", None)
        try:
            sensores = ler() if ler else {}
        except OSError:
            return []
        return [
            {"name": medida.label or nome, "value": medida.current}
            for nome, medidas in sensores.items()
            for medida in medidas
        ]

    @staticmethod
    def get_uptime() -> timedelta:
        from time import time

        return timedelta(seconds=int(time() - psutil.boot_time()))

    @staticmethod
    def get_process_count() -> int:
        return len(psutil.pids())

    @staticmethod
    def get_web_server() -> str:
        """O que está atendendo este processo."""
        for nome in ("uvicorn", "gunicorn", "hypercorn"):
            if nome in sys.modules:
                return f"{nome} {metadata.version(nome)}"
        return ""


def _uso(nome: str, usado: int, total: int) -> dict[str, Any]:
    return {
        "name": nome,
        "used": usado,
        "total": total,
        "free": total - usado,
        "percent": usado / total * 100 if total else 0,
    }


def _modelo_do_processador() -> tuple[str, str]:
    if os.name == "nt":
        import winreg

        try:
            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
            ) as chave:
                fabricante = winreg.QueryValueEx(chave, "VendorIdentifier")[0]
                return str(fabricante), str(winreg.QueryValueEx(chave, "ProcessorNameString")[0]).strip()
        except OSError:
            return "", platform.processor()
    try:
        texto = Path("/proc/cpuinfo").read_text("utf-8", "replace")
    except OSError:
        return "", platform.processor()
    campos = {
        nome.strip(): valor.strip()
        for nome, _, valor in (linha.partition(":") for linha in reversed(texto.splitlines()))
    }
    return campos.get("vendor_id", ""), campos.get("model name", "") or platform.processor()


def _local(nome: str) -> bool:
    return nome == "lo" or "loopback" in nome.lower()


def _tipo_da_placa(nome: str) -> str:
    nome = nome.lower()
    if any(parte in nome for parte in ("wi-fi", "wifi", "wlan", "wireless")) or nome.startswith("wl"):
        return "Wi-Fi"
    if any(
        parte in nome for parte in ("veth", "docker", "br-", "virbr", "vethernet", "vmware", "tun", "tap")
    ):
        return "Virtual"
    return "Ethernet"
