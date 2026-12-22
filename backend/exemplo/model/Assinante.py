from typing import Any

from nucleo.core.excecoes import NucleoError
from nucleo.core.relogio import agora
from nucleo.database import TRecord

PLANOS = {"essencial": ("Essencial", 5990), "completo": ("Completo", 9990), "estudio": ("Estúdio", 17990)}
PAGAMENTOS = {"pix": "Pix Automático", "cartao": "Cartão", "boleto": "Boleto"}
STATUS = {
    "ativa": ("Ativa", "success"),
    "teste": ("Em teste", "info"),
    "atraso": ("Em atraso", "warning"),
    "suspensa": ("Suspensa", "danger"),
    "cancelada": ("Cancelada", "default"),
}


class Assinante(TRecord):
    TABLENAME = "assinante"
    PRIMARYKEY = "id"
    IDPOLICY = "max"

    def on_before_store(self, objeto: Any) -> None:
        """O valor vem do plano, nunca da tela."""
        if objeto.plano not in PLANOS or objeto.pagamento not in PAGAMENTOS:
            raise NucleoError("Plano ou forma de pagamento inválidos.")
        gravado = Assinante.find(objeto.id) if objeto.id else None
        if gravado is None:
            objeto.cadastro = objeto.cadastro or agora().strftime("%Y-%m-%d")
            objeto.ciclo = objeto.ciclo or "mensal"
            objeto.status = objeto.status or "ativa"
        ciclo = objeto.ciclo or (gravado.ciclo if gravado else None)
        objeto.valor = PLANOS[objeto.plano][1] * (10 if ciclo == "anual" else 1)
