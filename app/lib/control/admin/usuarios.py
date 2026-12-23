"""O que as telas de usuário têm em comum: a do administrador e a do gestor da unidade.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from app.lib.control.admin.cadastro import CadastroDoTemplate, codigo, texto
from app.lib.control.lista import ListaDoTemplate, sim_ou_nao
from app.lib.util.ApplicationTranslator import _t
from app.model.admin.SystemUser import SystemUser
from app.model.administradores import manter_administrador
from app.model.apoio import data_e_hora, eh_o_usuario_da_sessao, usuario_da_sessao
from app.model.communication.alcance import administra
from app.service.auth.ApplicationAuthenticationService import ApplicationAuthenticationService
from app.service.auth.SystemEmailService import SystemEmailService
from app.service.auth.SystemLoginAttemptService import SystemLoginAttemptService
from app.service.auth.SystemPasswordService import SystemPasswordService
from app.service.log.SystemAuthLogService import AuthEvent, SystemAuthLogService
from app.service.system.SystemHookService import SystemHookService
from nucleo.core import AdiantiApplicationConfig
from nucleo.core.adianti_core_application import AdiantiCoreApplication
from nucleo.core.excecoes import NucleoError
from nucleo.database import TTransaction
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
                "accepted_term_policy", _t("Terms of use"), "center", 150, False, 820, transformador=_aceite()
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

    def _copiar(self, usuario: SystemUser) -> None:
        usuario.clone_user()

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
            with manter_administrador():
                usuario.store()

        self._mudar(param, trocar)
        self.on_reload({})

    def on_clone(self, param: Any) -> None:
        self._mudar(param, self._copiar, em_si=True)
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
        """Passa a usar o sistema como outra pessoa. Os logs guardam quem fez isso."""
        with TTransaction.open("permission"):
            usuario = self._usuario((param or {}).get("id"))
            if usuario.active != "Y":
                raise NucleoError(_t("Inactive user"))
            ApplicationAuthenticationService.start_impersonation(usuario)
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


def _aceite() -> Callable[[Any, Any], TElement]:
    """O endereço e o navegador guardados como prova são dado pessoal: só quem administra o sistema recebe."""
    tudo = administra(usuario_da_sessao())
    return lambda valor, usuario: _selo_do_aceite(valor, usuario, tudo)


def _selo_do_aceite(valor: Any, usuario: Any, tudo: bool) -> TElement:
    selo = sim_ou_nao(valor)
    if valor == "Y":
        linhas = [f"{_t('Date')}: {data_e_hora(usuario.accepted_term_policy_at)}"]
        ip, _, programa = str((tudo and usuario.accepted_term_policy_data) or "").partition(" user_agent=")
        if ip:
            linhas.append(f"IP: {ip.removeprefix('ip=')}")
        if programa:
            linhas.append(f"{_t('Browser')}: {programa}")
        conteudo = [TElement.tag("div", linha) for linha in linhas]
        selo.set_popover(_t("Terms of use and privacy policy"), conteudo, "left")
    return selo


def _email(dados: Any) -> str | None:
    return str(dados.email or "").strip() or None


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
        propria = TPassword("current_password")
        propria.disable_auto_complete()
        propria.set_size("100%")
        dica = _t("Only to change password or e-mail")
        propria.set_property("placeholder", dica)
        self.form.add_fields([TLabel(_t("Your own password"))], [propria])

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
            self._confirmar_quem_muda(dados)
            with TTransaction.open("permission"):
                with manter_administrador():
                    usuario = self._gravar(dados)
                self.form.set_data(usuario)
        except Exception as erro:
            self._falhou(erro)
            return None
        self._avisar_gravado(usuario)
        return usuario

    def _confirmar_quem_muda(self, dados: Any) -> None:
        """Trocar a senha ou o e-mail de outra pessoa pede a senha de quem está fazendo a troca.

        Sem isto, uma tela esquecida aberta entrega qualquer conta. Criar uma pessoa não pede: não há conta
        a tomar. Fica fora da transação de `on_save` para a tentativa errada contar mesmo sem gravar nada.
        """
        if not dados.id or eh_o_usuario_da_sessao(dados.id):  # `_gravar` manda a própria conta para o Perfil
            return
        with TTransaction.open("permission"):
            usuario = SystemUser(dados.id)
            self._exigir_alcance(usuario)
            muda = bool(dados.password) or _email(dados) != (usuario.email or None)
        if not muda:
            return
        if not dados.current_password:
            raise NucleoError(
                _t("Type your own password to change the password or the e-mail of this person")
            )
        ApplicationAuthenticationService.confirm_password(dados.current_password)

    def _gravar(self, dados: Any) -> SystemUser:
        novo = not dados.id
        usuario = SystemUser() if novo else SystemUser(dados.id)
        if novo:
            usuario.active = "Y"
            if not dados.password:
                raise NucleoError(_t("The field ^1 is required", _t("Password")))
        else:
            self._exigir_alcance(usuario)
        do_login = SystemUser.new_from_login(dados.login, False)
        if do_login is not None and do_login.id != usuario.id:
            raise NucleoError(_t("An user with this login is already registered"))
        email = _email(dados)
        if eh_o_usuario_da_sessao(usuario.id) and (dados.password or email != (usuario.email or None)):
            # é pelo e-mail que se recupera a senha: a tela aberta não basta para trocar nenhum dos dois
            raise NucleoError(_t("To change your own e-mail or password, use the Profile screen"))
        nomes = ("name", "login", "frontpage_id", "custom_code")
        for nome in (*nomes, *(nome for nome, _ in EXTRAS if com_extras())):
            setattr(usuario, nome, getattr(dados, nome) or None)
        SystemEmailService.check(usuario, email)
        antigo, usuario.email = usuario.email, email
        self._completar(usuario, dados)
        if dados.password:
            SystemPasswordService.check_new(dados.password, dados.repassword)
        usuario.store()
        if not novo and antigo != email:
            SystemEmailService.register_change(usuario, antigo)
        if dados.password:
            SystemPasswordService.set_password(usuario, dados.password)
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
