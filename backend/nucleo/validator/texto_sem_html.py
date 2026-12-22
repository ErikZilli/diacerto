"""Conta caracteres de texto rico, sem as marcas de HTML."""

from __future__ import annotations

import re
from typing import Any

from nucleo.util.std_class import to_text


def tamanho_sem_html(valor: Any) -> int:
    texto = re.sub(r"<p><br></p>", " ", to_text(valor), flags=re.IGNORECASE)
    texto = re.sub(r"<[^>]+>", "", texto)
    return len(re.sub(r"&nbsp;", " ", texto, flags=re.IGNORECASE))
