"""Endereço de quem pede, para contar pedidos e tentativas."""

from __future__ import annotations

from ipaddress import ip_address, ip_network


def rede_de(texto: str) -> str:
    """No IPv6 vale o bloco /64, que é o que cada cliente recebe: contar um a um daria tentativas sem fim."""
    try:
        ip = ip_address(texto)
    except ValueError:
        return texto
    if ip.version == 4:
        return str(ip)
    return str(ip.ipv4_mapped or ip_network(f"{ip}/64", strict=False).network_address)
