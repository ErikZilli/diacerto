"""Que arquivos do sistema mudaram desde o último registro.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from nucleo.core import AdiantiApplicationConfig


class AdiantiFileHashGeneratorService:
    """O registro é feito na publicação, com `python -m arquivos`. A origem compara com o framework
    original; aqui a comparação é com a versão publicada, e arquivo novo também aparece.

    Serve para achar mudança esquecida. Quem pode trocar um arquivo pode trocar o registro junto.
    """

    RAIZ = Path(__file__).resolve().parents[3]
    PASTAS = ("app", "lib")
    ENTRADAS = ("*.py", "menu*.xml")  # na raiz: o servidor, a linha de comando e os menus
    REMOVED = "R"
    MODIFIED = "M"
    NEW = "N"
    EQUAL = "E"

    @classmethod
    def _registro(cls) -> Path:
        geral = AdiantiApplicationConfig.get().get("general", {})
        return cls.RAIZ / str(geral.get("files_manifest") or "tmp/arquivos.json")

    @classmethod
    def generate(cls) -> dict[str, str]:
        """`{caminho: sha256}`. Banco, cache e arquivo gerado ficam de fora."""
        achados = {}
        arquivos = [a for pasta in cls.PASTAS for a in sorted((cls.RAIZ / pasta).rglob("*"))]
        arquivos += [a for padrao in cls.ENTRADAS for a in sorted(cls.RAIZ.glob(padrao))]
        for arquivo in arquivos:
            partes = arquivo.relative_to(cls.RAIZ)
            fora = "__pycache__" in partes.parts or partes.parts[:2] == ("app", "output")
            fora = fora or any(parte.endswith(".egg-info") for parte in partes.parts)  # o pip gera em lib/
            if fora or ".db" in arquivo.suffix or not arquivo.is_file():
                continue
            achados[partes.as_posix()] = hashlib.sha256(arquivo.read_bytes()).hexdigest()
        return achados

    @classmethod
    def generate_file(cls) -> int:
        """Grava o registro e devolve quantos arquivos entraram."""
        achados = cls.generate()
        registro = cls._registro()
        registro.parent.mkdir(parents=True, exist_ok=True)
        registro.write_text(json.dumps(achados, indent=1), "utf-8")
        return len(achados)

    @classmethod
    def compare(cls, strict: bool = True) -> dict[str, str] | None:
        """`{caminho: situação}`, ou None sem registro. Com `strict`, só o que mudou."""
        try:
            antes: dict[str, str] = json.loads(cls._registro().read_text("utf-8"))
        except FileNotFoundError:
            return None
        agora = cls.generate()
        situacao = {}
        for nome in sorted(antes.keys() | agora.keys()):
            if nome not in agora:
                situacao[nome] = cls.REMOVED
            elif nome not in antes:
                situacao[nome] = cls.NEW
            elif antes[nome] != agora[nome]:
                situacao[nome] = cls.MODIFIED
            elif not strict:
                situacao[nome] = cls.EQUAL
        return situacao
