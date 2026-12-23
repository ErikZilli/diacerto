"""Preferências do sistema: e-mail de saída e termos de uso.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from typing import Any

from app.lib.control.admin.cadastro import texto
from app.lib.util.ApplicationTranslator import _t
from app.lib.util.cifra import cifrar
from app.model.admin.SystemPreference import SystemPreference
from app.model.admin.SystemUser import SystemUser
from nucleo.control import TAction, TPage
from nucleo.database import TTransaction
from nucleo.util.std_class import StdClass
from nucleo.validator import TEmailValidator, TFieldValidator
from nucleo.widget.dialog import TMessage, TToast
from nucleo.widget.form import TCombo, THtmlEditor, TLabel, TPassword
from nucleo.wrapper import BootstrapFormBuilder

SENHA = "smtp_pass"
DO_SERVIDOR = ("smtp_host", "smtp_port", "smtp_user")
CONTEXTO_DA_SENHA = f"system_preference.value:{SENHA}"


class SystemPreferenceForm(TPage):
    """Não herda do cadastro padrão: o `on_edit` dele abriria qualquer preferência, a senha também."""

    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self.set_page_title(_t("Preferences"))
        self.form = BootstrapFormBuilder("form_preferences")
        autentica = TCombo("smtp_auth")
        autentica.add_items({"1": _t("Yes"), "0": _t("No")})
        autentica.set_size("100%")
        senha = TPassword(SENHA)
        senha.disable_auto_complete()
        senha.set_size("100%")
        senha.set_property("placeholder", _t("Leave blank to keep the current one"))
        servidor, porta = texto("smtp_host", _t("SMTP Host")), texto("smtp_port", _t("SMTP Port"), maximo=5)
        servidor.set_property("placeholder", "ssl://smtp.exemplo.com.br")
        porta.add_validation(_t("SMTP Port"), _Porta())
        remetente, suporte = texto("mail_from", _t("Mail from")), texto("mail_support", _t("Support mail"))
        for email, rotulo in ((remetente, _t("Mail from")), (suporte, _t("Support mail"))):
            email.add_validation(rotulo, TEmailValidator())
        termos = THtmlEditor("term_policy")
        termos.set_size("100%", 250)
        for rotulo, campo in (
            (_t("Mail from"), remetente),
            (_t("SMTP Auth"), autentica),
            (_t("SMTP Host"), servidor),
            (_t("SMTP Port"), porta),
            (_t("SMTP User"), texto("smtp_user", _t("SMTP User"))),
            (_t("SMTP Pass"), senha),
            (_t("Support mail"), suporte),
            (_t("Terms of use and privacy policy"), termos),
        ):
            self.form.add_fields([TLabel(rotulo)], [campo])
        salvar = self.form.add_action(_t("Save"), TAction([self, "on_save"]), "fas:check")
        salvar.add_style_class("btn-primary")
        self.add(self.form)

    def on_edit(self, param: Any = None) -> None:
        with TTransaction.open("permission"):
            gravadas = SystemPreference.get_all_preferences()
        gravadas.pop(SENHA, None)
        self.form.set_data(StdClass(**gravadas))

    def on_save(self, param: Any = None) -> None:
        self.form.validate()
        dados = dict(self.form.get_data())
        senha = dados.pop(SENHA)
        with TTransaction.open("permission"):
            if (dados["term_policy"] or "") != (SystemPreference.get_preference("term_policy") or ""):
                # o texto mudou: todos aceitam de novo
                aceitaram = SystemUser.where("accepted_term_policy", "=", "Y")
                aceitaram.set("accepted_term_policy", "N").set("accepted_term_policy_at", None)
                aceitaram.set("accepted_term_policy_data", None).update()
            gravadas = SystemPreference.get_all_preferences()
            # senha guardada só vai para o servidor em que foi digitada: trocar o endereço não a leva junto
            mudou = any(str(gravadas.get(nome) or "") != str(dados[nome] or "") for nome in DO_SERVIDOR)
            zerar = not senha and mudou and bool(gravadas.get(SENHA))
            for nome, valor in dados.items():
                SystemPreference.set_preference(nome, valor)
            if senha:  # cifrada, para não aparecer nem no banco nem no log de SQL
                SystemPreference.set_preference(SENHA, cifrar(senha, CONTEXTO_DA_SENHA))
            elif zerar or dados["smtp_auth"] == "0":
                SystemPreference.set_preference(SENHA, None)
        self.form.set_data(StdClass(**dados))
        TToast.show("success", _t("Record saved"))
        if zerar and dados["smtp_auth"] != "0":
            TMessage("warning", _t("The mail server changed, so the SMTP password was erased. Type it again"))


class _Porta(TFieldValidator):
    """Vazia vale. O TNumericValidator recusa campo vazio, como na origem."""

    def validate(self, label: str, value: Any, parameters: Any = None) -> None:
        if value and not (str(value).isdecimal() and 0 < int(value) < 65536):
            self._recusar("The field ^1 must be numeric", label)
