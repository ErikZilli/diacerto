from typing import Any

from nucleo.core.excecoes import NucleoError
from nucleo.core.relogio import agora
from nucleo.database import TRecord

PACOTES = {
    "essencial": ("Essencial", 5990),
    "completo": ("Completo", 9990),
    "exclusivo": ("Exclusivo", 17990),
}
PAGAMENTOS = {"pix": "Pix", "cartao": "Cartão", "boleto": "Boleto"}
STATUS = {
    "ativo": ("Ativo", "success"),
    "triagem": ("Em análise", "info"),
    "atraso": ("Em atraso", "warning"),
    "suspenso": ("Suspenso", "danger"),
    "cancelado": ("Cancelado", "default"),
}


class Cliente(TRecord):
    TABLENAME = "cliente"
    PRIMARYKEY = "id"
    IDPOLICY = "max"

    def on_before_store(self, objeto: Any) -> None:
        """O valor vem do pacote, nunca da tela."""
        if objeto.pacote not in PACOTES or objeto.pagamento not in PAGAMENTOS:
            raise NucleoError("Pacote ou forma de pagamento inválidos.")
        gravado = Cliente.find(objeto.id) if objeto.id else None
        if gravado is None:
            objeto.cadastro = objeto.cadastro or agora().strftime("%Y-%m-%d")
            objeto.porte = objeto.porte or "pequeno"
            objeto.status = objeto.status or "ativo"
        porte = objeto.porte or (gravado.porte if gravado else None)
        objeto.valor = PACOTES[objeto.pacote][1] * (10 if porte == "grande" else 1)
