"""Leitura dos menus do template, que ficam na raiz do projeto, como na origem."""

from pathlib import Path

MENUS = Path(__file__).resolve().parents[3]
