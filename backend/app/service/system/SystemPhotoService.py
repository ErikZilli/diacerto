"""Foto de cada pessoa: confere, reduz, guarda e dá o endereço para quem está vendo a tela.

Na origem a foto é `app/images/photos/<login>.jpg`, aberta a qualquer um pelo endereço, e o arquivo enviado
fica como veio. Aqui ela é desenhada de novo, então não sobra nada do arquivo original (nem a localização que
o celular grava), e o endereço vale só para a pessoa que abriu a tela, por uma hora.

Escrito por Erik Zilli em 2026.
"""

from __future__ import annotations

import secrets
import threading
import warnings
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps

from app.lib.util.ApplicationTranslator import _t
from nucleo.core import AdiantiApplicationConfig
from nucleo.core.arquivos import esquecer_anexo, registrar_anexo, url_de_download
from nucleo.core.excecoes import NucleoError
from nucleo.widget.base import TElement
from nucleo.widget.util import TImage

STUB = "/stub.png"  # em frontend/public
EXTENSOES = ("jpg", "jpeg", "png")
MAXIMO_MB = 5
_LADO = 256
_MENOR_LADO = 48
_MAIOR_LADO = 4096  # a foto comum de celular tem 4032 x 3024
_MAIS_PONTOS = 20_000_000  # aberta, a imagem ocupa até 4 bytes por ponto na memória
_uma_por_vez = threading.Lock()  # várias pessoas juntas não somam a memória de cada foto


class SystemPhotoService:
    @staticmethod
    def _arquivo(user_id: Any) -> Path:
        pasta = AdiantiApplicationConfig.get().get("files", {}).get("attachments_dir") or "files"
        return Path(pasta) / "fotos" / f"{int(user_id)}.jpg"

    @staticmethod
    def open(source: Path) -> Image.Image:
        """Confere e reduz, sem gravar. Vale o conteúdo, e não a extensão."""
        return _abrir(source)

    @classmethod
    def store(cls, user_id: Any, source: Path | Image.Image) -> None:
        """`source`: o arquivo recebido, ou o que `open` devolveu."""
        foto = source if isinstance(source, Image.Image) else cls.open(source)
        destino = cls._arquivo(user_id)
        destino.parent.mkdir(parents=True, exist_ok=True)
        # troca de uma vez: quem está vendo a tela não pega o arquivo pela metade
        provisorio = destino.with_name(f"{secrets.token_hex(8)}.tmp")
        try:
            foto.save(provisorio, "JPEG", quality=88)
            provisorio.replace(destino)
        finally:
            provisorio.unlink(missing_ok=True)
        registrar_anexo(destino, "foto.jpg")

    @classmethod
    def delete(cls, user_id: Any) -> None:
        arquivo = cls._arquivo(user_id)
        esquecer_anexo(arquivo)
        arquivo.unlink(missing_ok=True)

    @classmethod
    def exists(cls, user_id: Any) -> bool:
        return cls._arquivo(user_id).is_file()

    @classmethod
    def get_url(cls, user_id: Any) -> str:
        """Só chame para alguém que esta tela pode mostrar: é isto que libera a foto. Sem foto, a reserva."""
        if user_id is None or not cls.exists(user_id):
            return STUB
        return url_de_download(cls._arquivo(user_id), "foto.jpg")

    @classmethod
    def get_image(cls, user_id: Any, class_name: str = "") -> TElement:
        """Redonda. Sem texto alternativo: o nome da pessoa sempre está ao lado."""
        moldura = TElement.tag("span", None, {"class": f"foto-da-pessoa {class_name}".strip()})
        moldura.add(TImage(cls.get_url(user_id)))
        return moldura


def _abrir(caminho: Path) -> Image.Image:
    """A foto quadrada, em pé e sem transparência. O tamanho é conferido antes de abrir os pontos."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(caminho, formats=("JPEG", "PNG")) as original:
                largura, altura = original.size
                if min(largura, altura) < _MENOR_LADO:
                    aviso = "The photo is too small: at least ^1 pixels on each side"
                    raise NucleoError(_t(aviso, _MENOR_LADO))
                if max(largura, altura) > _MAIOR_LADO or largura * altura > _MAIS_PONTOS:
                    aviso = "The photo is too large: at most ^1 pixels on each side"
                    raise NucleoError(_t(aviso, _MAIOR_LADO))
                with _uma_por_vez:
                    return _reduzir(original)
    except NucleoError:
        raise
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise NucleoError(_t("The file is not a valid JPG or PNG image")) from None


def _reduzir(original: Image.Image) -> Image.Image:
    """Diminui antes de girar e converter: cada um desses passos faz outra cópia da imagem."""
    original.draft("RGB", (_LADO * 4, _LADO * 4))  # JPEG grande abre já reduzido
    escala = min(original.size) / (_LADO * 4)
    # NEAREST é o único que não copia a imagem inteira quando há transparência. O corte final suaviza
    lados = [max(round(lado / escala), 1) for lado in original.size] if escala > 1 else original.size
    menor = original.resize((lados[0], lados[1]), Image.Resampling.NEAREST)
    em_pe = ImageOps.exif_transpose(menor).convert("RGBA")
    quadrada = ImageOps.fit(em_pe, (_LADO, _LADO), Image.Resampling.LANCZOS)
    fundo = Image.new("RGB", quadrada.size, "white")
    fundo.paste(quadrada, mask=quadrada.getchannel("A"))
    return fundo
