from decimal import Decimal, InvalidOperation
from typing import Any

from nucleo.core.excecoes import NucleoError
from nucleo.database import TRecord


class Venda(TRecord):
    TABLENAME = "venda"
    PRIMARYKEY = "id"
    IDPOLICY = "max"

    def on_before_store(self, objeto: Any) -> None:
        """A célula editada manda "1.234,56"; o banco guarda 1234.56."""
        texto = str(objeto.valor)
        if "," in texto:
            texto = texto.replace(".", "").replace(",", ".")
        try:
            valor = Decimal(texto)
        except InvalidOperation:
            raise NucleoError("Valor inválido.") from None
        if not valor.is_finite() or not 0 < valor < 1_000_000:
            raise NucleoError("O valor precisa ficar entre 0 e 1 milhão.")
        objeto.valor = float(round(valor, 2))
