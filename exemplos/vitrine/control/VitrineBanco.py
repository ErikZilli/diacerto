from typing import Any

from exemplos.vitrine.model.Assinante import Assinante
from exemplos.vitrine.model.Cidade import Cidade
from exemplos.vitrine.model.Etapa import Etapa
from nucleo.control import TAction, TPage
from nucleo.core import AdiantiCoreApplication
from nucleo.core.excecoes import ValidacaoError
from nucleo.database import TCriteria, TFilter
from nucleo.widget.dialog import TMessage
from nucleo.widget.form import TEntry, TLabel
from nucleo.widget.wrapper import (
    TDBArrowStep,
    TDBCheckGroup,
    TDBCheckList,
    TDBCombo,
    TDBEntry,
    TDBMultiCombo,
    TDBMultiSearch,
    TDBRadioGroup,
    TDBSeekButton,
    TDBSelect,
    TDBSortList,
    TDBUniqueSearch,
)
from nucleo.wrapper import BootstrapFormBuilder


class VitrineBanco(TPage):
    """Os campos TDB* leem as opções do banco, com filtro e ordem."""

    def __init__(self, param: Any = None) -> None:
        super().__init__()
        self.set_page_title("Campos do banco")
        de_sc = TCriteria()
        de_sc.add(TFilter("uf", "=", "SC"))
        cidade = ("exemplo", Cidade, "id", "nome", "nome")
        etapa = ("exemplo", Etapa, "id", "nome", "ordem")
        combo, combo_sc = TDBCombo("cidade", *cidade), TDBCombo("cidade_sc", *cidade, de_sc)
        combo.enable_search()
        assinante = TDBUniqueSearch("assinante", "exemplo", Assinante, "id", "nome", "nome")
        assinantes = TDBMultiSearch("assinantes", "exemplo", Assinante, "id", "nome", "nome")
        assinantes.set_mask("{nome} ({plano})")
        lista = TDBSelect("lista", *cidade)
        lista.set_size("100%", 130)
        ordem = TDBSortList("ordem", *etapa)
        ordem.set_value([1, 2, 3, 4])
        passos = TDBArrowStep("passos", *etapa)
        passos.set_color_column("cor")
        nome_da_cidade = TEntry("nome_da_cidade")
        nome_da_cidade.set_editable(False)
        procurar = TDBSeekButton("procurar", "exemplo", "form_vitrine_banco", Cidade, "nome")
        procurar.set_size("30%")
        nome_da_cidade.set_size("60%")
        procurar.set_auxiliar(nome_da_cidade)

        self.form = BootstrapFormBuilder("form_vitrine_banco")
        self.form.set_form_title("Campos que leem do banco")
        for linha in (
            (("Cidade", combo), ("Só de SC", combo_sc)),
            (("Assinante (busca)", assinante), ("Assinantes (vários)", assinantes)),
            (("Nome com sugestões", TDBEntry("sugestao", "exemplo", Assinante, "nome")),),
            (("Procurar cidade", procurar),),
            (("Lista", lista), ("Lista fechada", TDBMultiCombo("fechada", *cidade))),
            (("Etapa", TDBRadioGroup("radio", *etapa)), ("Etapas", TDBCheckGroup("marcar", *etapa))),
            (("Ordem", ordem),),
            (("Passos", passos),),
            (("Cidades de SC", TDBCheckList("tabela", *cidade, de_sc)),),
        ):
            self.form.add_fields(*[parte for rotulo, campo in linha for parte in ([TLabel(rotulo)], [campo])])
        self.form.add_field(nome_da_cidade)
        enviar = self.form.add_action("Enviar", TAction([self, "on_enviar"]), "fas:paper-plane")
        enviar.add_style_class("btn-primary")
        self.add(self.form)

    def on_enviar(self, param: Any = None) -> None:
        from exemplos.vitrine.control.VitrineCampos import _resumo

        dados = self.form.get_data()
        self.form.set_data(dados)
        try:
            self.form.validate()
        except ValidacaoError as erro:
            AdiantiCoreApplication.mostrar_erro(erro)
            return
        TMessage(
            "info", _resumo({n: v for n, v in dados if v}) or "Nada escolhido.", None, "O Python recebeu"
        )
