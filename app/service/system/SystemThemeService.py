"""O visual da casca: modo claro ou escuro da tela e do menu, cores e o CSS próprio da instalação.

Na origem a escolha fica só no navegador (`localStorage`). Aqui ela é da pessoa e vale em qualquer aparelho.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import re
from typing import Any

from app.model.admin.SystemUserTheme import SystemUserTheme
from app.model.apoio import onde, transacao, usuario_da_sessao
from app.service.log.acesso import quem_personifica
from nucleo.core import AdiantiApplicationConfig
from nucleo.registry import TSession

MODOS = ("light", "dark")
_DE_FABRICA = {"main_mode": "light", "menu_mode": "dark"}
_COR = re.compile(r"#[0-9a-f]{3,8}|[a-z]+|rgba?\([\d\s.,%/]+\)", re.IGNORECASE)
_NOME = re.compile(r"[a-z0-9_-]+", re.IGNORECASE)


class SystemThemeService:
    @classmethod
    def get_data(cls) -> dict[str, Any]:
        """O que a casca precisa saber. Quem ainda não entrou vê o modo de `login_mode`."""
        config = AdiantiApplicationConfig.get()
        template = config.get("template", {})
        tema, barra = template.get("theme", {}), template.get("navbar", {})
        entrou = bool(TSession.get_value("logged"))
        dados: dict[str, Any] = {}
        for modo, padrao in _DE_FABRICA.items():
            dados[modo] = tema.get(modo) if tema.get(modo) in MODOS else padrao
        if not entrou:
            dados["main_mode"] = tema.get("login_mode") if tema.get("login_mode") in MODOS else "light"
        else:
            escolha = cls._escolha()
            for modo in _DE_FABRICA:
                if str(barra.get(f"has_{modo}_switch")) == "1":  # desligado, vale o da configuração
                    dados[modo] = escolha.get(modo) or dados[modo]
                    dados[f"{modo}_switch"] = True
        for cor in ("menu_dark_color", "menu_light_color"):
            if _COR.fullmatch(str(tema.get(cor) or "")):
                dados[cor] = tema[cor]
        if str(tema.get("box_layout")) == "1":
            dados["box_layout"] = True
        if str(template.get("respect_reduced_motion")) == "1":
            dados["respect_reduced_motion"] = True
        if str(template.get("dialogs", {}).get("use_swal")) == "1":
            dados["centered_dialogs"] = True
        nome = str(config.get("general", {}).get("theme") or "")
        if _NOME.fullmatch(nome):
            dados["stylesheet"] = f"/temas/{nome}.css"
        return dados

    @staticmethod
    def _guardado() -> SystemUserTheme | None:
        achados = onde(SystemUserTheme, system_user_id=usuario_da_sessao()).load()
        return achados[0] if achados else None

    @classmethod
    def _escolha(cls) -> dict[str, Any]:
        with transacao("permission"):
            guardado = cls._guardado()
            return guardado.to_array() if guardado else {}

    @classmethod
    def save(cls, param: Any) -> None:
        """Guarda `main_mode` ou `menu_mode`. Na conta de outra pessoa a troca só vale na tela."""
        escolhido = {modo: param[modo] for modo in _DE_FABRICA if (param or {}).get(modo) in MODOS}
        if not escolhido or quem_personifica():
            return
        with transacao("permission"):
            tema = cls._guardado()
            if tema is None:
                tema = SystemUserTheme()
                tema["system_user_id"] = usuario_da_sessao()
            for modo, valor in escolhido.items():
                tema[modo] = valor
            tema.store()
