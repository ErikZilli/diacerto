"""O que as telas de usuário têm em comum: a do administrador e a do gestor da unidade.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from app.control.admin.cadastro import CadastroDoTemplate, codigo, texto
from app.control.lista import ListaDoTemplate, sim_ou_nao
from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemUser import SystemUser
from app.model.apoio import data_e_hora, eh_o_usuario_da_sessao
from app.service.auth.ApplicationAuthenticationService import ApplicationAuthenticationService, marca_da_senha
from app.service.auth.SystemLoginAttemptService import SystemLoginAttemptService
from app.service.auth.SystemPasswordService import SystemPasswordService
from app.service.log.SystemAccessLogService import SystemAccessLogService
from app.service.log.SystemAuthLogService import AuthEvent, SystemAuthLogService
from app.service.system.SystemHookService import SystemHookService
from nucleo.core import AdiantiApplicationConfig
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.excecoes import NucleoError
from nucleo.database import TTransaction
from nucleo.registry import TSession
from nucleo.validator import TEmailValidator
from nucleo.widget.base import TElement, TScript
from nucleo.widget.form import TCombo, TEntry, TLabel, TPassword
from nucleo.widget.wrapper import TDBUniqueSearch

EXTRAS = (("address", "Address"), ("phone", "Phone"), ("function_name", "Function"), ("about", "About"))


def _permissao(nome: str, padrao: str = "1") -> bool:
    return str(AdiantiApplicationConfig.get().get("permission", {}).get(nome, padrao)) == "1"


def com_extras() -> bool:
    return _permissao("additional_user_fields")


class ListaDeUsuarios(ListaDoTemplate):
    def _montar_usuarios(self, cadastro: str) -> None:
        self._preparar("permission", "SystemUser", _t("Users"))
        ativo = TCombo("active")
        ativo.add_items({"Y": _t("Yes"), "N": _t("No")})
        self._filtro("Id", TEntry("id"), "=")
        self._filtro(_t("Name"), TEntry("name"))
        self._filtro(_t("Email"), TEntry("email"))
        self._filtro(_t("Active"), ativo, "=")
        self._coluna("id", "Id", "center", 70)
        self._coluna("name", _t("Name"))
        self._coluna("login", _t("Login name"), some_em=820)
        self._coluna("email", _t("Email"), some_em=1100)
        # o segredo cifrado não pode sair no arquivo exportado
        self._coluna(
            "otp_secret", "2FA", "center", 80, ordena=False, transformador=sim_ou_nao
        ).disable_printing()
        if str(AdiantiApplicationConfig.get().get("general", {}).get("require_terms")) == "1":
            self._coluna(
                "accepted_term_policy", _t("Terms of use"), "center", 150, False, 820, transformador=_aceite
            )
        self._coluna("active", _t("Active"), "center", 90, False, 500, transformador=sim_ou_nao)
        self._editar_e_excluir(cadastro, _permissao("user_deletion"))
        self._acao(_t("Clone"), [self, "on_clone"], "far:clone green", grava=True)
        self._acao(_t("Activate/Deactivate"), [self, "on_turn_on_off"], "fas:power-off orange", grava=True)
        self._acao(_t("Impersonation"), [self, "on_impersonation"], "far:user-circle gray", grava=True)
        self._acao(_t("Unlock login"), [self, "on_unlock_login"], "fas:unlock blue", grava=True)
        self._acao(
            _t("Disable two-factor authentication"),
            [self, "on_unlock"],
            "fas:shield-halved gray",
            grava=True,
            se=lambda usuario: bool(usuario.otp_secret),
        )
        self._montar(cadastro)

    def _exigir_alcance(self, usuario: SystemUser) -> None:
        """A lista da unidade recusa quem não é dela. O critério da lista já vale para todas."""

    def _mudar(self, param: Any, mudanca: Callable[[SystemUser], None], em_si: bool = False) -> None:
        """Abre o usuário da linha, confere se a pessoa pode mexer nele e aplica `mudanca` na transação."""
        id = (param or {}).get("id")
        with TTransaction.open("permission"):
            usuario = self._usuario(id, em_si)
            mudanca(usuario)

    def _usuario(self, id: Any, em_si: bool = False) -> SystemUser:
        if not id:
            raise NucleoError(_t("Invalid parameter (^1) in ^2", "id", "param"))
        self._conferir_criterio(SystemUser, id)
        if not em_si and eh_o_usuario_da_sessao(id):
            raise NucleoError(_t("You can not do this with your own user"))
        usuario = SystemUser(id)
        self._exigir_alcance(usuario)
        return usuario

    def on_turn_on_off(self, param: Any) -> None:
        def trocar(usuario: SystemUser) -> None:
            usuario.active = "N" if usuario.active == "Y" else "Y"
            usuario.store()

        self._mudar(param, trocar)
        self.on_reload({})

    def on_clone(self, param: Any) -> None:
        self._mudar(param, lambda usuario: usuario.clone_user(), em_si=True)
        self.on_reload({})

    def on_unlock(self, param: Any) -> None:
        """Desliga a verificação em duas etapas de quem perdeu o aparelho."""

        def desligar(usuario: SystemUser) -> None:
            usuario.otp_secret = usuario.otp_last_step = None
            usuario.store()
            SystemAuthLogService.register(AuthEvent.TWO_FACTOR_OFF, usuario.id)

        self._mudar(param, desligar)
        self.on_reload({})

    def on_unlock_login(self, param: Any) -> None:
        """Libera quem errou a senha vezes demais."""
        logins: list[str] = []
        self._mudar(param, lambda usuario: logins.append(str(usuario.login)), em_si=True)
        SystemLoginAttemptService.unlock("entrada", logins[0])
        self._avisar(_t("Login unlocked"))

    def on_impersonation(self, param: Any) -> None:
        """Passa a usar o sistema como outra pessoa. O log de acesso guarda quem fez isso."""
        quem = str(TSession.get_value("login"))
        with TTransaction.open("permission"):
            usuario = self._usuario((param or {}).get("id"))
            if usuario.active != "Y":
                raise NucleoError(_t("Inactive user"))
            TSession.free_session()  # nada de uma pessoa passa para a outra
            TSession.regenerate()
            ApplicationAuthenticationService.load_session_vars(usuario)
            ApplicationAuthenticationService.set_unit(None)
        SystemAccessLogService.register_login(True, quem)
        TScript.create("reload_shell")
        AdiantiCoreApplication.goto_page("EmptyPage")

    def delete(self, param: Any = None) -> None:
        try:
            if not _permissao("user_deletion"):
                raise NucleoError(_t("Permission denied"))
            with TTransaction.open("permission"):
                self._usuario((param or {}).get("key") or (param or {}).get("id"))
        except Exception as erro:
            AdiantiCoreApplication.mostrar_erro(erro)
            return
        super().delete(param)

    def delete_collection(self, param: Any = None) -> None:
        """A lista não marca várias linhas, e a exclusão em grupo não passaria pelas regras de `delete`."""
        raise NucleoError(_t("Permission denied"))


def _aceite(valor: Any, usuario: Any) -> TElement:
    selo = sim_ou_nao(valor)
    if valor == "Y":
        selo.set_property("title", f"{data_e_hora(usuario.accepted_term_policy_at)}")
    return selo


class CadastroDeUsuario(CadastroDoTemplate):
    def _preparar_usuario(self, lista: str) -> None:
        self._preparar("SystemUser", lista, _t("User"))
        email = texto("email", _t("Email"))
        email.add_validation(_t("Email"), TEmailValidator())
        inicial = TDBUniqueSearch("frontpage_id", "permission", "SystemProgram", "id", "name", "name")
        inicial.set_size("100%")
        self.form.append_page(_t("User"))
        self.form.add_fields([TLabel("Id")], [codigo()])
        self.form.add_fields([TLabel(_t("Name"))], [texto("name", _t("Name"), True)])
        self.form.add_fields([TLabel(_t("Login name"))], [texto("login", _t("Login name"), True)])
        self.form.add_fields([TLabel(_t("Email"))], [email])
        if com_extras():
            for nome, rotulo in EXTRAS:
                self.form.add_fields([TLabel(_t(rotulo))], [texto(nome, _t(rotulo))])
        self.form.add_fields([TLabel(_t("Front page"))], [inicial])
        self.form.add_fields([TLabel(_t("Custom code"))], [texto("custom_code", _t("Custom code"))])
        for nome, rotulo in (("password", _t("Password")), ("repassword", _t("Password confirmation"))):
            senha = TPassword(nome)
            senha.disable_auto_complete()
            senha.set_size("100%")
            self.form.add_fields([TLabel(rotulo)], [senha])

    # para cada tela completar
    def _exigir_alcance(self, usuario: SystemUser) -> None: ...

    def _completar(self, usuario: SystemUser, dados: Any) -> None:
        """Antes de gravar."""

    def _ligar(self, usuario: SystemUser, dados: Any) -> None:
        """Depois de gravar, na mesma transação."""

    def on_save(self, param: Any = None) -> Any:
        try:
            self.form.validate()
            dados = self.form.get_data()
            with TTransaction.open("permission"):
                usuario = self._gravar(dados)
                self.form.set_data(usuario)
        except Exception as erro:
            self._falhou(erro)
            return None
        self._avisar_gravado(usuario)
        return usuario

    def _gravar(self, dados: Any) -> SystemUser:
        novo = not dados.id
        usuario = SystemUser() if novo else SystemUser(dados.id)
        if novo:
            usuario.active = "Y"
            if not dados.password:
                raise NucleoError(_t("The field ^1 is required", _t("Password")))
            if dados.email and SystemUser.new_from_email(dados.email, False):
                raise NucleoError(_t("An user with this e-mail is already registered"))
        else:
            self._exigir_alcance(usuario)
        do_login = SystemUser.new_from_login(dados.login, False)
        if do_login is not None and do_login.id != usuario.id:
            raise NucleoError(_t("An user with this login is already registered"))
        nomes = ("name", "login", "email", "frontpage_id", "custom_code")
        for nome in (*nomes, *(nome for nome, _ in EXTRAS if com_extras())):
            setattr(usuario, nome, getattr(dados, nome) or None)
        self._completar(usuario, dados)
        if dados.password:
            SystemPasswordService.check_new(dados.password, dados.repassword)
        usuario.store()
        if dados.password:
            SystemPasswordService.set_password(usuario, dados.password)
            if eh_o_usuario_da_sessao(usuario.id):  # senão a própria pessoa cairia
                TSession.set_value("password_mark", marca_da_senha(usuario))
        self._ligar(usuario, dados)
        if novo:
            SystemHookService.on_after_user_creation(usuario)
        return usuario

    def on_edit(self, param: Any = None) -> Any:
        chave = (param or {}).get("key")
        if chave in (None, ""):
            self.form.clear(True)
            return None
        with TTransaction.open("permission"):
            usuario = SystemUser(chave)
            self._exigir_alcance(usuario)
            usuario.password = None
            self.form.set_data(usuario)
            self._mostrar_ligacoes(usuario)
        return usuario

    def _mostrar_ligacoes(self, usuario: SystemUser) -> None:
        """Marca os grupos, papéis e o que mais a tela tiver."""


# --- gestor da unidade -----------------------------------------------------------------------------------


def grupos_de_administrador() -> list[str]:
    return [str(id) for id in AdiantiApplicationConfig.get().get("permission", {}).get("admin_groups") or ()]


def exigir_da_unidade(usuario: SystemUser) -> None:
    """O gestor só mexe em quem é da unidade dele, e nunca em um administrador: trocar a senha de um ou
    entrar como ele daria o sistema inteiro. A origem deixa."""
    unidade = TSession.get_value("userunitid")
    dele = unidade is not None and str(usuario.system_unit_id) == str(unidade)
    administra = {str(id) for id in usuario.get_system_user_group_ids()} & set(grupos_de_administrador())
    if not dele or administra:
        raise NucleoError(_t("Permission denied"))
