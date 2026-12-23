"""O que as telas de quem ainda não entrou têm em volta do formulário: imagem de fundo e logo.

Os dois vêm da seção `[login]` da configuração. Vale endereço (`https://...`) ou arquivo de frontend/public
(`/logo.png`).

Escrito por Erik Zilli em 2026.
"""

from __future__ import annotations

from typing import Any

from nucleo.core import AdiantiApplicationConfig
from nucleo.widget.base import TElement
from nucleo.widget.form import TModalForm
from nucleo.widget.util import TImage


def _imagem(opcao: str, classe: str, descricao: str = "") -> TElement | None:
    endereco = str(AdiantiApplicationConfig.get().get("login", {}).get(opcao) or "").strip()
    if not endereco:
        return None
    imagem = TImage(endereco)
    imagem.set_property("alt", descricao)
    return TElement.tag("div", imagem, {"class": classe})


def por_logo(form: TModalForm, nome: str) -> None:
    """Com logo configurado, ele toma o lugar do título, como na origem. `nome` é o texto da imagem."""
    if logo := _imagem("logo", "logo-da-entrada", nome):
        form.set_form_title("")
        form.add_row_content(logo)


def com_fundo(conteudo: Any) -> Any:
    fundo = _imagem("background", "fundo-da-entrada")
    return TElement.tag("section", [fundo, conteudo]) if fundo else conteudo
