"""Arquivos que entram (envio) e saem (download), sem o navegador nunca ver nem escolher um caminho.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import secrets
import time
from pathlib import Path
from typing import Any, BinaryIO

from nucleo.core.adianti_application_config import AdiantiApplicationConfig
from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.assinatura import _hmac, abrir, assinar
from nucleo.core.contexto import requisicao_atual
from nucleo.core.excecoes import NaoEncontradoError, NucleoError, PermissaoNegadaError

UMA_HORA = 3600
_MAXIMO_PENDENTE = 100  # por sessão, para ninguém encher o disco
_CODIGO = re.compile(r"[A-Za-z0-9_-]{32}")
_ENVIO = "AdiantiUploaderService"
_DOWNLOAD = "AdiantiDownload"
_REGISTRO = ".registro"
# Recusadas mesmo que a tela não limite extensões
_PERIGOSAS = frozenset(
    "php php3 php4 php5 phtml phar asp aspx jsp shtml pl cgi py sh bash exe bat cmd com msi scr ps1 "
    "vbs js jar dll htaccess".split()
)
_RESERVADOS = re.compile(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?")
_log = logging.getLogger("nucleo.engine")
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


def _pendentes() -> list[list[Any]]:
    """`[código, vencimento]` do que esta sessão enviou e ainda não salvou."""
    from nucleo.registry.tsession import TSession

    return [par for par in TSession.get_value("envios_pendentes") or [] if par[1] > time.time()]


def _guardar_pendentes(pendentes: list[list[Any]]) -> None:
    from nucleo.registry.tsession import TSession

    TSession.set_value("envios_pendentes", pendentes)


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
    if regra["page"] != str(requisicao_atual().params.get("class") or ""):
        raise PermissaoNegadaError(_t("Permission denied"))  # permissão conferida em outra classe
    pendentes = _pendentes()
    if len(pendentes) >= _MAXIMO_PENDENTE:
        raise NucleoError(_t("Too many files waiting. Save the form before sending more"))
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
    _guardar_pendentes([*pendentes, [codigo, ficha["vence"]]])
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
    _guardar_pendentes([par for par in _pendentes() if par[0] != codigo])
    return pasta / f"{codigo}.dados", ficha["nome"]


def tamanho_do_envio(codigo: Any) -> int:
    """Em bytes, do que espera ser gravado. Código que não existe dá zero: `consumir_envio` é que recusa."""
    if not isinstance(codigo, str) or not _CODIGO.fullmatch(codigo):
        return 0
    try:
        return (_pasta_de_envios() / f"{codigo}.dados").stat().st_size
    except FileNotFoundError:
        return 0


def _limpar(pasta: Path, idade: int) -> None:
    limite = time.time() - idade
    for arquivo in pasta.iterdir():
        try:
            if arquivo.is_file() and arquivo.stat().st_mtime < limite:
                arquivo.unlink(missing_ok=True)
        except OSError:
            continue  # em uso por outro pedido


# --- anexos ------------------------------------------------------------------------------------------
# O caminho gravado no banco pode ter entrado por outra porta (outro formulário, o serviço REST). Por isso
# só é anexo o arquivo que o próprio envio registrou, em `.registro`, dentro de uma destas pastas.


def _pastas_de_anexos() -> dict[str, Path]:
    return {
        "anexos": Path(_config("attachments_dir", "files")),
        "banco": pasta_dos_arquivos_do_banco(),
    }


def codigo_do_servidor(texto: str) -> str:
    """Sempre o mesmo para o mesmo texto, e ninguém calcula sem a chave do servidor."""
    return _hmac(f"arquivo:{texto}".encode()).hex()[:32]


def pasta_dos_arquivos_do_banco() -> Path:
    """Cópias em disco dos arquivos guardados em coluna."""
    return Path(_config("binary_dir", "tmp/anexos"))


def _dentro(caminho: str | Path, pasta: Path) -> str | None:
    """Caminho a partir de `pasta`, ou None se estiver fora dela, mesmo por `..` ou link simbólico."""
    try:
        inteiro = os.path.abspath(caminho)
        # primeiro só pelo texto: resolver um endereço de rede já faria o servidor conectar nele
        if not Path(inteiro).is_relative_to(os.path.abspath(pasta)):
            return None
        relativo = Path(inteiro).resolve().relative_to(pasta.resolve())
    except (ValueError, OSError):
        return None
    return None if relativo.parts[:1] in ((), (_REGISTRO,)) else relativo.as_posix()


def _achar(caminho: str | Path, pastas: dict[str, Path]) -> tuple[str, str] | None:
    for nome, pasta in pastas.items():
        if relativo := _dentro(caminho, pasta):
            return nome, relativo
    return None


def _codigo_do_anexo(relativo: str) -> str:
    """Não depende da chave do servidor: trocar a chave não pode desligar os anexos já gravados."""
    return hashlib.sha256(relativo.encode()).hexdigest()[:32]


def _ficha_do_anexo(pasta: Path, relativo: str) -> Path:
    return pasta / _REGISTRO / f"{_codigo_do_anexo(relativo)}.json"


def _ler_ficha(pasta: Path, codigo: str) -> dict[str, str] | None:
    if not re.fullmatch(r"[0-9a-f]{32}", codigo):
        return None
    try:
        ficha: dict[str, str] = json.loads((pasta / _REGISTRO / f"{codigo}.json").read_text("utf-8"))
    except (FileNotFoundError, ValueError):
        return None
    return ficha


def registrar_anexo(caminho: str | Path, nome: str) -> None:
    """Marca o arquivo como anexo. Só quem grava o envio chama: é o que libera o download."""
    achado = _achar(caminho, _pastas_de_anexos())
    if achado is None:
        raise NucleoError("Anexo fora da pasta de files.attachments_dir")
    ficha = _ficha_do_anexo(_pastas_de_anexos()[achado[0]], achado[1])
    ficha.parent.mkdir(parents=True, exist_ok=True)
    ficha.write_text(json.dumps({"arquivo": achado[1], "nome": nome}), "utf-8")


def conferir_pasta_de_anexos(pasta: str | Path) -> None:
    if _achar(Path(pasta) / "x", _pastas_de_anexos()) is None:
        raise NucleoError("Anexo fora da pasta de files.attachments_dir")


def esquecer_anexo(caminho: str | Path) -> None:
    if achado := _achar(caminho, _pastas_de_anexos()):
        _ficha_do_anexo(_pastas_de_anexos()[achado[0]], achado[1]).unlink(missing_ok=True)


def nome_do_anexo(caminho: str | Path) -> str | None:
    """Nome que o arquivo tinha ao ser enviado, ou None se não é um anexo registrado."""
    achado = _achar(caminho, _pastas_de_anexos())
    if achado is None:
        return None
    ficha = _ler_ficha(_pastas_de_anexos()[achado[0]], _codigo_do_anexo(achado[1]))
    return str(ficha["nome"]) if ficha and ficha["arquivo"] == achado[1] else None


def url_do_anexo(caminho: str, conferir: tuple[str, str, Any] | None = None) -> str | None:
    """Endereço do anexo, ou None (com aviso no log) se o arquivo não é um anexo registrado.

    `conferir` está em `url_de_download`.
    """
    nome = nome_do_anexo(caminho)
    if nome is None:
        _log.warning("Caminho que não é de um anexo em um campo de arquivo: %.200r", caminho)
        return None
    return url_de_download(caminho, nome, conferir)


# --- saída -------------------------------------------------------------------------------------------


def _pasta_de_saida() -> Path:
    return Path(_config("output_dir", "app/output"))


def _pastas_de_download() -> dict[str, Path]:
    extras = {f"extra{i}": Path(pasta) for i, pasta in enumerate(_config("download_dirs", ()))}
    return {**_pastas_de_anexos(), "saida": _pasta_de_saida(), **extras}


def _pode_baixar(caminho: Path) -> tuple[str, str] | None:
    """Nome da pasta permitida e caminho dentro dela. Em pasta de anexos, só o que está registrado."""
    achado = _achar(caminho, _pastas_de_download())
    if achado and achado[0] in _pastas_de_anexos() and nome_do_anexo(caminho) is None:
        return None
    return achado


def novo_arquivo_de_saida(extensao: str) -> Path:
    """Caminho novo para uma exportação. Aproveita e apaga as que já passaram de uma hora."""
    pasta = _pasta_de_saida()
    pasta.mkdir(parents=True, exist_ok=True)
    _limpar(pasta, UMA_HORA)
    return pasta / f"{secrets.token_hex(16)}.{extensao}"


def url_de_download(
    caminho: str | Path, nome: str | None = None, conferir: tuple[str, str, Any] | None = None
) -> str:
    """Endereço que baixa o arquivo, só para o usuário atual e por uma hora.

    Só sai arquivo das pastas de anexos, de `files.output_dir` e de `files.download_dirs`.

    `conferir` é `(classe, método, id)`: a cada download, `classe.método({"id": id})` roda de novo e recusa
    com um erro. Sem ele, quem perdeu o acesso ainda baixa até o link vencer.
    """
    achado = _pode_baixar(Path(caminho))
    if achado is None:
        _log.warning("Download fora das pastas permitidas: %.200r", str(caminho))
        raise NucleoError("Arquivo fora das pastas de files.download_dirs")
    pasta, arquivo = achado
    if pasta in _pastas_de_anexos():
        arquivo = _codigo_do_anexo(arquivo)
    dados: dict[str, Any] = {"dir": pasta, "file": arquivo, "name": nome_seguro(nome or Path(caminho).name)}
    if conferir is not None:
        dados["check"] = list(conferir)
    return f"/engine/download?signed={assinar(dados, _DOWNLOAD, validade=UMA_HORA)}"


def _conferir_acesso(classe: str, metodo: str, id: Any) -> None:
    """Classe e método vêm do endereço assinado: quem escreveu foi o servidor."""
    from nucleo.core.adianti_core_loader import AdiantiCoreLoader

    tela = AdiantiCoreLoader.autoload(classe)
    if tela is None:
        raise NaoEncontradoError(_t("File not found"))
    getattr(tela, metodo)({"id": id})


def arquivo_para_baixar(assinado: Any) -> tuple[Path, str]:
    """O endereço leva o nome da pasta e um código, ou o caminho a partir dela. Confere tudo de novo."""
    dados = abrir(assinado, _DOWNLOAD)
    if "check" in dados:
        _conferir_acesso(*dados["check"])
    pasta, arquivo = _pastas_de_download().get(str(dados.get("dir"))), str(dados.get("file") or "")
    if pasta is not None and dados["dir"] in _pastas_de_anexos():
        arquivo = str((_ler_ficha(pasta, arquivo) or {}).get("arquivo") or "")
    if pasta is None or not arquivo:
        raise NaoEncontradoError(_t("File not found"))
    caminho = pasta / arquivo
    if _pode_baixar(caminho) is None or not caminho.is_file():
        raise NaoEncontradoError(_t("File not found"))
    return caminho, dados["name"]
