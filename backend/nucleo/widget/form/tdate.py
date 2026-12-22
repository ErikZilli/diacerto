"""Data com máscara na tela e formato do banco no objeto.

Na origem, `get_data` devolve a data na máscara da tela. Aqui devolve no formato do banco.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from datetime import date, datetime, time
from typing import Any

from nucleo.core.adianti_core_translator import AdiantiCoreTranslator
from nucleo.core.excecoes import ValidacaoError
from nucleo.util.std_class import to_text
from nucleo.widget.form.campos_com_acao import CampoComSaida, CampoComTroca

_CODIGOS = (("yyyy", "%Y"), ("mm", "%m"), ("dd", "%d"), ("hh", "%H"), ("ii", "%M"), ("ss", "%S"))


class TDate(CampoComTroca, CampoComSaida):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._mask = "dd/mm/yyyy"
        self._database_mask = "yyyy-mm-dd"

    def set_mask(self, mask: str) -> None:
        self._mask = mask

    def get_mask(self) -> str:
        return self._mask

    def set_database_mask(self, mask: str) -> None:
        self._database_mask = mask

    def get_database_mask(self) -> str:
        return self._database_mask

    @staticmethod
    def convert_to_mask(value: Any, from_mask: str, to_mask: str) -> Any:
        """Devolve o valor como veio se ele não for uma data em `from_mask`. Em lista, converte cada um."""
        if isinstance(value, list):
            return [TDate.convert_to_mask(item, from_mask, to_mask) for item in value]
        data = _ler(value, from_mask)
        return data.strftime(_codigos(to_mask)) if data else value

    @classmethod
    def date2us(cls, date: Any) -> Any:
        return cls.convert_to_mask(date, "dd/mm/yyyy", "yyyy-mm-dd")

    @classmethod
    def date2br(cls, date: Any) -> Any:
        return cls.convert_to_mask(date, "yyyy-mm-dd", "dd/mm/yyyy")

    def get_post_data(self) -> Any:
        return self.convert_to_mask(super().get_post_data(), self._mask, self._database_mask)

    def validate(self) -> None:
        super().validate()
        if self._value not in (None, "") and not _ler(self._value, self._database_mask):
            raise ValidacaoError(f"{AdiantiCoreTranslator.translate('Invalid date')}: {to_text(self._value)}")

    def _props(self) -> dict[str, Any]:
        valor = self.convert_to_mask(self._value, self._database_mask, self._mask)
        return {**super()._props(), "value": valor, "mask": self._mask}


def _codigos(mascara: str) -> str:
    for texto, codigo in _CODIGOS:
        mascara = mascara.replace(texto, codigo)
    return mascara


def _ler(valor: Any, mascara: str) -> datetime | None:
    if isinstance(valor, datetime):
        return valor
    if isinstance(valor, date):
        return datetime.combine(valor, time())
    if isinstance(valor, time):
        return datetime.combine(date(1900, 1, 1), valor)
    texto = to_text(valor).strip()
    try:
        return datetime.strptime(texto, _codigos(mascara))
    except ValueError:
        pass
    try:  # o banco pode mandar mais do que a máscara pede: hora, segundos, fuso
        if mascara.startswith("yyyy-mm-dd") and len(texto) >= 10:
            return datetime.fromisoformat(texto)
        if mascara.startswith("hh:ii") and len(texto) > len(mascara):
            return datetime.combine(date(1900, 1, 1), time.fromisoformat(texto))
    except ValueError:
        pass
    return None
