from typing import Any

from exemplos.vitrine.model.Etapa import Etapa
from exemplos.vitrine.model.Negocio import Negocio
from nucleo.control import TAction, TPage
from nucleo.core.excecoes import NucleoError
from nucleo.database import TCriteria, TRepository, TTransaction
from nucleo.widget.container import TPanelGroup
from nucleo.widget.dialog import TToast
from nucleo.widget.util import TKanban


class VitrineKanban(TPage):
    """Quadro de vendas: arrastar o cartão grava a etapa e a ordem no banco."""

    def __init__(self, param: Any = None) -> None:
        super().__init__()
        self.set_page_title("Kanban")
        quadro = TKanban()
        quadro.set_item_drop_action(TAction([VitrineKanban, "on_mover"], {"static": "1"}))
        quadro.add_item_action("Ver", TAction([VitrineKanban, "on_ver"], {"static": "1"}), "far:eye blue")
        quadro.set_stage_height("60vh")
        ordenados = TCriteria.create({}, {"order": "ordem"})
        with TTransaction.open("exemplo"):
            for etapa in TRepository(Etapa).load(ordenados):
                quadro.add_stage(etapa.id, etapa.nome, etapa, f"{etapa.cor}22")
            for negocio in TRepository(Negocio).load(ordenados):
                quadro.add_item(
                    negocio.id, negocio.etapa_id, "{nome}", "<p>{interesse}</p>", negocio.cor, negocio
                )
        self.add(TPanelGroup.pack("Quadro de vendas", quadro))

    @staticmethod
    def on_ver(param: Any) -> None:
        with TTransaction.open("exemplo"):
            negocio = _negocio(param.get("key"))
        TToast.show("info", f"{negocio.nome}: {negocio.interesse}")

    @staticmethod
    def on_mover(param: Any) -> None:
        with TTransaction.open("exemplo"):
            negocio, etapa = _negocio(param.get("key")), Etapa.find(param.get("stage_id"))
            if etapa is None:
                raise NucleoError("Etapa não encontrada.")
            negocio.etapa_id, negocio.cor = etapa.id, etapa.cor
            negocio.store()
            for ordem, id_ in enumerate(param.get("order") or []):
                outro = _negocio(id_)
                if outro.etapa_id == etapa.id:
                    outro.ordem = ordem
                    outro.store()
        TToast.show("success", f"{negocio.nome} foi para {etapa.nome}")


def _negocio(id_: Any) -> Any:
    negocio = Negocio.find(id_)
    if negocio is None:
        raise NucleoError("Negócio não encontrado.")
    return negocio
