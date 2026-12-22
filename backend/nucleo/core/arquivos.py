"""Arquivos que entram (envio) e saem (download), sem o navegador nunca ver nem escolher um caminho."""

from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import time
from pathlib import Path
from typing import Any, BinaryIO

from nucleo.core.adianti_application_config import AdiantiApplicationConfig
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.assinatura import abrir, assinar
from nucleo.core.contexto import requisicao_atual
from nucleo.core.excecoes import NaoEncontradoError, NucleoError, PermissaoNegadaError

UMA_HORA = 3600
_CODIGO = re.compile(r"[A-Za-z0-9_-]{32}")
_ENVIO = "AdiantiUploaderService"
_DOWNLOAD = "AdiantiDownload"
# Recusadas mesmo que a tela não limite extensões
_PERIGOSAS = frozenset(
    "php php3 php4 php5 phtml phar pl cgi py sh bash exe bat cmd com msi scr ps1 vbs js jar dll "
    "htaccess".split()
)
_RESERVADOS = re.compile(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?")
_t = AdiantiCoreTranslator.translate


def _config(nome: str, padrao: Any) -> Any:
    return AdiantiApplicationConfig.get().get("files", {}).get(nome) or padrao


def nome_seguro(nome: str) -> str:
    """Só o nome, sem pasta, sem caractere que o Windows ou o cabeçalho HTTP não aceitam."""
    nome = re.split(r"[\\/]", nome)[-1]
    nome = re.sub(r'[\x00-\x1f\x7f<>:"|?*,;]', "_", nome).strip(" .")
    base, ponto, extensao = nome.rpartition(".")
    nome = f"{base[:100]}.{extensao[:20]}" if ponto else nome[:100]
    return f"_{nome}" if not nome or _RESERVADOS.fullmatch(nome) else nome


def id_do_arquivo(caminho: str) -> str:
    """`file_id` do contrato: identifica o arquivo sem mostrar onde ele está."""
    return hashlib.sha256(caminho.encode()).hexdigest()[:32]


# --- envio -------------------------------------------------------------------------------------------


def _pasta_de_envios() -> Path:
    pasta = Path(_config("upload_dir", "tmp/uploads"))
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


def _dono() -> str:
    from nucleo.registry.tsession import TSession

    return hashlib.sha256(TSession.get_id().encode()).hexdigest()


def assinar_envio(campo: str, extensoes: list[str] | None = None, limite_mb: float | None = None) -> str:
    """O campo de arquivo da página atual põe isto em `service.params.signed`."""
    pagina = str(requisicao_atual().params.get("class") or "")
    return assinar({"page": pagina, "ext": extensoes, "mb": limite_mb}, _ENVIO, "", campo)


def tamanho_maximo() -> int:
    """Maior envio aceito, em bytes, para qualquer campo."""
    return int(float(_config("max_upload_mb", 10)) * 1024 * 1024)


def guardar_envio(arquivo: BinaryIO, nome: str, campo: str, assinado: Any) -> dict[str, str]:
    """Guarda o arquivo recebido e devolve `{file_name, upload_id}`."""
    regra = abrir(assinado, _ENVIO, "", campo)
    nome = nome_seguro(nome)
    extensao = nome.rpartition(".")[2].lower() if "." in nome else ""
    aceitas = [str(e).lower().lstrip(".") for e in regra["ext"] or ()]
    # confere todos os pedaços: foto.php.jpg não passa
    if (aceitas and extensao not in aceitas) or _PERIGOSAS & set(nome.lower().split(".")[1:]):
        raise NucleoError(_t("Extension not allowed"))
    limite = min(tamanho_maximo(), int(float(regra["mb"]) * 1024 * 1024) if regra["mb"] else tamanho_maximo())

    pasta = _pasta_de_envios()
    _limpar(pasta, UMA_HORA)
    codigo = secrets.token_urlsafe(24)
    destino = pasta / f"{codigo}.dados"
    total = 0
    try:
        with destino.open("xb") as saida:
            while bloco := arquivo.read(1024 * 1024):
                total += len(bloco)
                if total > limite:
                    raise NucleoError(f"{_t('The file exceeds the upload limit')}: {limite // 1024} KB")
                saida.write(bloco)
    except NucleoError:
        destino.unlink(missing_ok=True)
        raise
    ficha = {
        "dono": _dono(),
        "page": regra["page"],
        "campo": campo,
        "nome": nome,
        "vence": time.time() + UMA_HORA,
    }
    (pasta / f"{codigo}.json").write_text(json.dumps(ficha), "utf-8")
    return {"file_name": nome, "upload_id": codigo}


def consumir_envio(codigo: Any, campo: str) -> tuple[Path, str]:
    """Caminho temporário e nome do arquivo enviado. Só funciona uma vez, para quem enviou, na mesma tela."""
    if not isinstance(codigo, str) or not _CODIGO.fullmatch(codigo):
        raise PermissaoNegadaError(_t("Permission denied"))
    pasta = _pasta_de_envios()
    ficha_original, tomada = pasta / f"{codigo}.json", pasta / f"{codigo}.usado"
    try:
        ficha = json.loads(ficha_original.read_text("utf-8"))
    except (FileNotFoundError, ValueError):
        raise NucleoError(_t("File not found")) from None
    esperado = (_dono(), str(requisicao_atual().params.get("class") or ""), campo)
    if (ficha["dono"], ficha["page"], ficha["campo"]) != esperado or time.time() > ficha["vence"]:
        raise PermissaoNegadaError(_t("Permission denied"))
    try:
        os.rename(ficha_original, tomada)  # quem renomeia primeiro leva: dois pedidos juntos não usam o mesmo
    except OSError:
        raise NucleoError(_t("File not found")) from None
    tomada.unlink(missing_ok=True)
    return pasta / f"{codigo}.dados", ficha["nome"]


def _limpar(pasta: Path, idade: int) -> None:
    limite = time.time() - idade
    for arquivo in pasta.iterdir():
        try:
            if arquivo.is_file() and arquivo.stat().st_mtime < limite:
                arquivo.unlink(missing_ok=True)
        except OSError:
            continue  # em uso por outro pedido


# --- saída -------------------------------------------------------------------------------------------


def novo_arquivo_de_saida(extensao: str) -> Path:
    """Caminho novo para uma exportação. Aproveita e apaga as que já passaram de uma hora."""
    pasta = Path(_config("output_dir", "app/output"))
    pasta.mkdir(parents=True, exist_ok=True)
    _limpar(pasta, UMA_HORA)
    return pasta / f"{secrets.token_hex(16)}.{extensao}"


def url_de_download(caminho: str | Path, nome: str | None = None) -> str:
    """Endereço que baixa o arquivo, só para o usuário atual e por uma hora."""
    dados = {"path": str(caminho), "name": nome_seguro(nome or Path(caminho).name)}
    return f"/engine/download?signed={assinar(dados, _DOWNLOAD, validade=UMA_HORA)}"


def arquivo_para_baixar(assinado: Any) -> tuple[Path, str]:
    dados = abrir(assinado, _DOWNLOAD)
    caminho = Path(dados["path"])
    if not caminho.is_file():
        raise NaoEncontradoError(_t("File not found"))
    return caminho, dados["name"]
