from typing import Any

from exemplos.vitrine.model.Assinante import PAGAMENTOS, PLANOS
from nucleo.base import TStandardForm
from nucleo.control import TAction
from nucleo.validator import TEmailValidator, TMaxLengthValidator, TRequiredValidator
from nucleo.widget.form import TCombo, TDate, TEntry, TLabel
from nucleo.wrapper import BootstrapFormBuilder


class AssinanteForm(TStandardForm):
    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title("Novo")
        self.set_database("exemplo")
        self.set_active_record("Assinante")
        self.set_use_toast(True)
        self.set_after_save_action(TAction(["AssinanteList", "on_reload"]))

        id, nome, email, fone, obs = (TEntry(n) for n in ("id", "nome", "email", "fone", "obs"))
        cadastro, proxima = TDate("cadastro"), TDate("proxima")
        plano, pagamento = TCombo("plano"), TCombo("pagamento")
        plano.add_items({chave: nome for chave, (nome, _) in PLANOS.items()})
        pagamento.add_items(PAGAMENTOS)
        id.set_editable(False)
        cadastro.set_editable(False)
        nome.set_max_length(120)
        email.set_input_type("email")
        fone.set_mask("(99) 99999-9999")
        for campo, tamanho in ((id, 110), (nome, 576), (email, 576), (fone, 230), (cadastro, 170)):
            campo.set_size(tamanho)
        for campo, tamanho in ((plano, 230), (pagamento, 230), (proxima, 170)):
            campo.set_size(tamanho)

        self.form = BootstrapFormBuilder("form_assinante")
        self.form.set_form_title("Novo assinante")
        self.form.append_page("Dados")
        self.form.add_fields([TLabel("Id")], [id])
        self.form.add_fields([TLabel("Nome")], [nome])
        self.form.add_fields([TLabel("E-mail")], [email])
        self.form.add_fields([TLabel("Telefone")], [fone])
        self.form.add_fields([TLabel("Cadastro")], [cadastro])
        self.form.append_page("Assinatura")
        self.form.add_fields([TLabel("Plano")], [plano])
        self.form.add_fields([TLabel("Pagamento")], [pagamento])
        self.form.add_fields([TLabel("Próxima cobrança")], [proxima])
        self.form.append_page("Observações")
        self.form.add_fields([TLabel("Observação")], [obs])
        self.form.silent_field("cadastro")  # só mostra: o que voltar do navegador não é gravado

        nome.add_validation("Nome", TRequiredValidator())
        nome.add_validation("Nome", TMaxLengthValidator(), [120])
        email.add_validation("E-mail", TRequiredValidator())
        email.add_validation("E-mail", TEmailValidator())
        plano.add_validation("Plano", TRequiredValidator())
        pagamento.add_validation("Pagamento", TRequiredValidator())

        salvar = self.form.add_action("Salvar", TAction([self, "on_save"]), "fas:floppy-disk")
        salvar.add_style_class("btn-primary")
        self.form.add_action_link("Limpar", TAction([self, "on_clear"]), "fas:eraser red")
        self.form.add_action_link("Voltar", TAction(["AssinanteList", "on_reload"]), "fas:arrow-left blue")
        self.add(self.form)

    def on_edit(self, param: Any = None) -> Any:
        assinante = super().on_edit(param)
        if assinante is not None:
            self.set_page_title("Editar")
            self.form.set_form_title("Editar assinante")
        return assinante
