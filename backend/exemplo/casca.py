"""O que fica em volta das páginas do exemplo: menu, usuário, empresa."""

from __future__ import annotations

from typing import Any

from nucleo.core.relogio import agora
from nucleo.widget.base import TElement


def casca() -> dict[str, Any]:
    dia = TElement.tag("b", agora().strftime("%d/%m/%Y"))
    relogio = TElement.tag("i", None, {"class": "fas fa-clock ico so-grande"})
    return {
        "app": {"name": "Diacerto"},
        "public": ["user", "notifications", "toolbar"],  # o exemplo não tem login
        "company": {"name": "Estúdio Fôlego", "subtitle": "Pilates e ioga online"},
        "home": {"class": "AssinanteList"},
        "menu": [
            {
                "label": "Cadastros",
                "icon": "fas:folder-open",
                "items": [
                    {
                        "label": "Assinantes",
                        "icon": "fas:users",
                        "action": {"class": "AssinanteList"},
                        "related": ["AssinanteForm"],
                    }
                ],
            }
        ],
        "menu_note": "Demonstração com dados fictícios, servidor em Python.",
        "toolbar": [TElement.tag("span", [relogio, " ", dia]).show()],
        "notifications": {"count": 0, "items": []},
        "user": {"name": "Renata Sales", "email": "renata@exemplo.com.br", "role": "Administradora"},
        "footer": {"left": "Estúdio Fôlego", "right": "Diacerto, demonstração. Nenhum dinheiro real."},
    }
