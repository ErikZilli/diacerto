"""Lista de usuários do sistema.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from app.todos import *
from nucleo.todos import *


class SystemUserList(SystemStandardList):
    _cadastro = "SystemUserForm"

    def __init__(self, param: Any = None) -> None:
        super().__init__(param)
        self._preparar("permission", "SystemUser", _t("Users"))
        ativo = TCombo("active")
        ativo.add_items({"Y": _t("Yes"), "N": _t("No")})
        self._filtro("Id", TEntry("id"), "=")
        self._filtro(_t("Name"), TEntry("name"))
        self._filtro(_t("Email"), TEntry("email"))
        self._filtro(_t("Active"), ativo, "=")

        sim_ou_nao = self._sim_ou_nao
        self._coluna("id", "Id", "center", 70)
        self._coluna("name", _t("Name"))
        self._coluna("login", _t("Login name"), some_em=820)
        self._coluna("email", _t("Email"), some_em=1100)
        segredo = self._coluna("otp_secret", "2FA", "center", 80, ordena=False, transformador=sim_ou_nao)
        segredo.disable_printing()  # o segredo cifrado não pode sair no arquivo exportado
        if str(AdiantiApplicationConfig.get().get("general", {}).get("require_terms")) == "1":
            aceite = self._coluna("accepted_term_policy", _t("Terms of use"), "center", 150, False, 820)
            # o endereço e o navegador guardados como prova são dado pessoal: só para quem administra
            tudo = SystemUser.is_logged_user_admin()
            aceite.set_transformer(lambda valor, usuario: self._selo_do_aceite(valor, usuario, tudo))
        self._coluna("active", _t("Active"), "center", 90, False, 500, transformador=sim_ou_nao)

        self._editar_e_excluir(self._cadastro, self._pode_excluir())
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
        self._montar(self._cadastro)

    # --- ajudas: com `_`, o navegador não chama ------------------------------------------------------

    @staticmethod
    def _pode_excluir() -> bool:
        return str(AdiantiApplicationConfig.get().get("permission", {}).get("user_deletion", "1")) == "1"

    @staticmethod
    def _selo_do_aceite(valor: Any, usuario: Any, tudo: bool) -> TElement:
        selo = SystemStandardList._sim_ou_nao(valor)
        if valor == "Y":
            quando = TDateTime.convert_to_mask(
                usuario.accepted_term_policy_at, "yyyy-mm-dd hh:ii:ss", "dd/mm/yyyy hh:ii"
            )
            linhas = [f"{_t('Date')}: {quando or ''}"]
            ip, _, programa = str((tudo and usuario.accepted_term_policy_data) or "").partition(
                " user_agent="
            )
            if ip:
                linhas.append(f"IP: {ip.removeprefix('ip=')}")
            if programa:
                linhas.append(f"{_t('Browser')}: {programa}")
            conteudo = [TElement.tag("div", linha) for linha in linhas]
            selo.set_popover(_t("Terms of use and privacy policy"), conteudo, "left")
        return selo

    def _exigir_alcance(self, usuario: SystemUser) -> None:
        """A lista da unidade recusa quem não é dela. O critério da lista já vale para todas."""

    def _copiar(self, usuario: SystemUser) -> None:
        usuario.clone_user()

    def _usuario(self, id: Any, em_si: bool = False) -> SystemUser:
        """O usuário da linha, se a pessoa pode mexer nele. Chamar dentro da transação."""
        if not id:
            raise NucleoError(_t("Invalid parameter (^1) in ^2", "id", "param"))
        self._conferir_criterio(SystemUser, id)
        if not em_si and SystemUser.is_logged_user(id):
            raise NucleoError(_t("You can not do this with your own user"))
        usuario = SystemUser(id)
        self._exigir_alcance(usuario)
        return usuario

    # --- ações da linha ------------------------------------------------------------------------------

    def on_turn_on_off(self, param: Any) -> None:
        with TTransaction.open("permission"):
            self._usuario((param or {}).get("id")).turn_on_off()
        self.on_reload({})

    def on_clone(self, param: Any) -> None:
        with TTransaction.open("permission"):
            self._copiar(self._usuario((param or {}).get("id"), em_si=True))
        self.on_reload({})

    def on_unlock(self, param: Any) -> None:
        """Desliga a verificação em duas etapas de quem perdeu o aparelho."""
        with TTransaction.open("permission"):
            usuario = self._usuario((param or {}).get("id"))
            usuario.otp_secret = usuario.otp_last_step = None
            usuario.store()
            SystemAuthLogService.register(AuthEvent.TWO_FACTOR_OFF, usuario.id)
        self.on_reload({})

    def on_unlock_login(self, param: Any) -> None:
        """Libera quem errou a senha vezes demais."""
        with TTransaction.open("permission"):
            login = str(self._usuario((param or {}).get("id"), em_si=True).login)
        SystemLoginAttemptService.unlock("entrada", login)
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
            if not self._pode_excluir():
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
