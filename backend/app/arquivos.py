"""Registra como estão os arquivos do sistema. Rodar na pasta backend, a cada publicação:

python -m app.arquivos

A tela "Arquivos alterados" compara com este registro.
"""

from __future__ import annotations

import sys

from app.service.system.AdiantiFileHashGeneratorService import AdiantiFileHashGeneratorService


def main() -> int:
    print(f"{AdiantiFileHashGeneratorService.generate_file()} arquivos registrados.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
