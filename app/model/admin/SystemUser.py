"""Usuário: entrada no sistema, grupos, unidades, papéis e o que ele pode executar.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any

from app.lib.util.ApplicationTranslator import _t
from app.lib.util.senha import conferir, gerar_hash, precisa_refazer
from app.model.admin.SystemGroup import SystemGroup
from app.model.admin.SystemGroupProgram import SystemGroupProgram
from app.model.admin.SystemPasswordReset import SystemPasswordReset
from app.model.admin.SystemProgram import SystemProgram
from app.model.admin.SystemProgramMethodRole import SystemProgramMethodRole
from app.model.admin.SystemRestToken import SystemRestToken
from app.model.admin.SystemRole import SystemRole
from app.model.admin.SystemUnit import SystemUnit
from app.model.admin.SystemUserGroup import SystemUserGroup
from app.model.admin.SystemUserOldPassword import SystemUserOldPassword
from app.model.admin.SystemUserProgram import SystemUserProgram
from app.model.admin.SystemUserRole import SystemUserRole
from app.model.admin.SystemUserTheme import SystemUserTheme
from app.model.admin.SystemUserUnit import SystemUserUnit
from app.model.administradores import manter_administrador
from app.model.apoio import eh_o_usuario_da_sessao, onde, usuario_da_sessao
from app.model.ligacoes import apagar
from app.model.log.SystemChangeLogTrait import SystemChangeLogTrait
from app.service.system.SystemPhotoService import SystemPhotoService
from nucleo.core.excecoes import NucleoError
from nucleo.database import TFilter, TRecord, TRepository

_DA_PESSOA = ("email", "password", "otp_secret", "otp_last_step", "session_hash", "custom_code")
_LIGACOES = (SystemUserGroup, SystemUserUnit, SystemUserProgram, SystemUserRole)


class SystemUser(SystemChangeLogTrait, TRecord):
    TABLENAME = "system_users"
    PRIMARYKEY = "id"
    IDPOLICY = "serial"

    def __init__(self, id: Any = None, call_object_load: bool = True) -> None:
        super().__init__(id, call_object_load)
        for coluna in (
            "name",
            "login",
            "password",
            "email",
            "phone",
            "address",
            "function_name",
            "about",
            "frontpage_id",
            "system_unit_id",
            "active",
            "accepted_term_policy",
            "accepted_term_policy_at",
            "accepted_term_policy_data",
            "custom_code",
            "otp_secret",
            "otp_last_step",
            "session_hash",
        ):
            self.add_attribute(coluna)

    # --- dados calculados ----------------------------------------------------------------------------

    def get_phone_trim(self) -> str:
        return re.sub(r"[^0-9]", "", str(self.phone or ""))

    def get_frontpage(self) -> SystemProgram | None:
        return SystemProgram.find(self.frontpage_id) if self.frontpage_id else None

    def get_frontpage_name(self) -> str | None:
        programa = self.get_frontpage()
        return programa.name if programa else None

    def get_unit(self) -> SystemUnit | None:
        return SystemUnit.find(self.system_unit_id) if self.system_unit_id else None

    def on_after_store(self, objeto: Any) -> None:
        """Conta desativada, senha trocada ou segundo fator ligado ou desligado: os códigos do REST são
        apagados. Só recusar não basta, porque eles voltariam a valer quando a mudança fosse desfeita."""
        from app.service.auth.SystemRestTokenService import SystemRestTokenService  # precisa deste modelo

        super().on_after_store(objeto)
        antes, depois = self._antes, dict(objeto)
        mudou = any(
            (depois[coluna] or None) != (antes.get(coluna) or None)
            for coluna in ("active", "password", "otp_secret")
            if coluna in depois
        )
        if antes and mudou:
            SystemRestTokenService.revoke(self.id)

    # --- a pessoa da sessão --------------------------------------------------------------------------

    @staticmethod
    def is_logged_user(id: Any) -> bool:
        return eh_o_usuario_da_sessao(id)

    @staticmethod
    def is_logged_user_admin() -> bool:
        """Quem está usando é de um grupo de `admin_groups`?"""
        from app.model.communication.alcance import administra  # precisa deste modelo

        return administra(usuario_da_sessao())

    def turn_on_off(self) -> None:
        """Ativa ou desativa. O sistema não fica sem administrador."""
        ligado: Any = getattr(self, "active", None)
        self.active = "N" if ligado == "Y" else "Y"
        with manter_administrador():
            self.store()

    # --- cópia e exclusão ----------------------------------------------------------------------------

    def clone_user(self, with_access: bool = True) -> None:
        """Grava uma cópia, com os mesmos acessos ou sem nenhum. Este objeto passa a ser a cópia.

        O login é único, então a cópia ganha outro. E-mail, senha, segundo fator e aceite dos termos são da
        pessoa e não são copiados: a cópia só entra depois de receber uma senha.
        """
        grupos, unidades = self.get_system_user_groups(), self.get_system_user_units()
        geridas = self.get_managed_unit_ids()
        programas, papeis = self.get_system_user_programs(), self.get_system_user_roles()
        del self.id
        self["name"] = f"{self['name']} (clone)"
        self["login"] = self._login_livre(f"{self['login']}-clone")
        for coluna in self.get_attributes():
            if coluna in _DA_PESSOA or coluna.startswith("accepted_term"):
                self[coluna] = None
        self.store()
        if not with_access:
            return
        for grupo in grupos:
            self.add_system_user_group(grupo)
        for unidade in unidades:
            self.add_system_user_unit(unidade, unidade.id in geridas)
        for programa in programas:
            self.add_system_user_program(programa)
        for papel in papeis:
            self.add_system_user_role(papel)

    @classmethod
    def _login_livre(cls, login: str) -> str:
        tentativa, numero = login, 1
        while cls.new_from_login(tentativa):
            numero += 1
            tentativa = f"{login}-{numero}"
        return tentativa

    def clear_parts(self) -> None:
        for ligacao in _LIGACOES:
            apagar(ligacao, system_user_id=self.id)

    def delete(self, id: Any = None) -> int:
        """Os documentos passam para o administrador. O resto está em `communication/saida.py`."""
        from app.model.communication.alcance import administra, unidades_de  # precisam deste modelo
        from app.model.communication.saida import tirar_pessoa

        id = id or self.id
        pessoa = SystemUser.find(id)
        unidades, administrava = unidades_de(id), administra(id)  # antes de apagar as ligações
        with manter_administrador():
            for ligacao in _LIGACOES:
                apagar(ligacao, system_user_id=id)
            for tabela in (SystemUserOldPassword, SystemPasswordReset, SystemRestToken, SystemUserTheme):
                onde(tabela, system_user_id=id).delete()
            apagados = super().delete(id)
        if pessoa is not None:
            tirar_pessoa(pessoa.id, pessoa.name, unidades, administrava)
            SystemPhotoService.delete(pessoa.id)
        return apagados

    # --- grupos, unidades, papéis e programas --------------------------------------------------------

    def add_system_user_group(self, systemgroup: SystemGroup) -> None:
        SystemUserGroup.create({"system_group_id": systemgroup.id, "system_user_id": self.id})

    def add_system_user_unit(self, systemunit: SystemUnit, manager: bool = False) -> None:
        gestor = "Y" if manager else None
        SystemUserUnit.create({"system_unit_id": systemunit.id, "system_user_id": self.id, "manager": gestor})

    def add_system_user_role(self, systemrole: SystemRole) -> None:
        SystemUserRole.create({"system_role_id": systemrole.id, "system_user_id": self.id})

    def add_system_user_program(self, systemprogram: SystemProgram) -> None:
        SystemUserProgram.create({"system_program_id": systemprogram.id, "system_user_id": self.id})

    def _ids(self, ligacao: type[TRecord], coluna: str) -> list[Any]:
        return [linha[coluna] for linha in onde(ligacao, system_user_id=self.id).order_by("id").load()]

    def _ligados(self, classe: type[TRecord], ligacao: type[TRecord], coluna: str) -> list[Any]:
        return onde(classe, id=self._ids(ligacao, coluna)).order_by("id").load()

    def get_system_user_groups(self) -> list[SystemGroup]:
        return self._ligados(SystemGroup, SystemUserGroup, "system_group_id")

    def get_system_user_units(self) -> list[SystemUnit]:
        return self._ligados(SystemUnit, SystemUserUnit, "system_unit_id")

    def get_system_user_roles(self) -> list[SystemRole]:
        return self._ligados(SystemRole, SystemUserRole, "system_role_id")

    def get_system_user_programs(self) -> list[SystemProgram]:
        return self._ligados(SystemProgram, SystemUserProgram, "system_program_id")

    def get_system_user_group_ids(self, as_string: bool = False) -> Any:
        return _lista(self._ids(SystemUserGroup, "system_group_id"), as_string)

    def get_system_user_role_ids(self, as_string: bool = False) -> Any:
        return _lista(self._ids(SystemUserRole, "system_role_id"), as_string)

    def get_system_user_unit_ids(self, as_string: bool = False) -> Any:
        return _lista(self._ids(SystemUserUnit, "system_unit_id"), as_string)

    def get_managed_unit_ids(self) -> list[int]:
        """Unidades de que a pessoa é gestora. Ser membro não basta."""
        dela = onde(SystemUserUnit, system_user_id=self.id, manager="Y").order_by("id").load()
        return [ligacao.system_unit_id for ligacao in dela]

    def get_system_user_group_names(self) -> str:
        return ",".join(str(grupo.name) for grupo in self.get_system_user_groups())

    def get_system_user_role_codes(self, as_string: bool = False) -> Any:
        return _lista([papel.custom_code for papel in self.get_system_user_roles()], as_string)

    def check_in_group(self, group: SystemGroup) -> bool:
        return onde(SystemUserGroup, system_user_id=self.id, system_group_id=group.id).count() > 0

    @classmethod
    def get_in_groups(cls, groups: Iterable[SystemGroup]) -> list[SystemUser]:
        """Usuários que estão em pelo menos um dos grupos, cada um uma vez."""
        ligacoes = onde(SystemUserGroup, system_group_id=[grupo.id for grupo in groups]).load()
        return onde(cls, id=[ligacao.system_user_id for ligacao in ligacoes]).order_by("id").load()

    # --- permissão -----------------------------------------------------------------------------------

    def get_all_programs(self) -> list[SystemProgram]:
        """Dos grupos e os dados direto ao usuário, cada um uma vez."""
        dos_grupos = onde(SystemGroupProgram, system_group_id=self.get_system_user_group_ids()).load()
        ids = {ligacao.system_program_id for ligacao in dos_grupos}
        ids.update(self._ids(SystemUserProgram, "system_program_id"))
        return onde(SystemProgram, id=ids).order_by("id").load()

    def get_programs(self) -> dict[str, bool]:
        """`{classe: True}`, como vai para a sessão em `programs`."""
        return {programa.controller: True for programa in self.get_all_programs()}

    def get_methods(self) -> dict[str, dict[str, bool]]:
        """`{classe: {método: pode?}}`, para `methods` na sessão. Só traz método restrito por papel."""
        papeis = set(self.get_system_user_role_ids())
        programas = {programa.id: programa.controller for programa in self.get_all_programs()}
        metodos: dict[str, dict[str, bool]] = {classe: {} for classe in programas.values()}
        for regra in onde(SystemProgramMethodRole, system_program_id=list(programas)).load():
            da_classe = metodos[programas[regra.system_program_id]]
            pode = da_classe.get(regra.method_name, False) or regra.system_role_id in papeis
            da_classe[regra.method_name] = pode
        return metodos

    def get_programs_list(self) -> dict[str, str]:
        """`{classe: nome}` em ordem de nome."""
        nomes = {programa.controller: str(programa.name) for programa in self.get_all_programs()}
        return dict(sorted(nomes.items(), key=lambda item: item[1]))

    # --- entrada no sistema --------------------------------------------------------------------------

    @classmethod
    def validate(cls, login: str) -> SystemUser:
        """Confere se o usuário existe e está ativo."""
        usuario = cls.new_from_login(login)
        if usuario is None:
            raise NucleoError(_t("User not found or wrong password"))
        usuario._exigir_ativo()
        return usuario

    def _exigir_ativo(self) -> None:
        if self.active != "Y":
            raise NucleoError(_t("Inactive user"))

    @staticmethod
    def password_hash(password: str) -> str:
        return gerar_hash(password)

    @classmethod
    def authenticate(cls, login: str, password: str) -> SystemUser:
        """Devolve o usuário, ou erro. A mensagem e o tempo são os mesmos para login errado e senha errada."""
        usuario = cls.new_from_login(login)
        confere = conferir(password, usuario.password if usuario else None)
        if usuario is None or not confere:
            raise NucleoError(_t("User not found or wrong password"))
        usuario._exigir_ativo()
        if precisa_refazer(usuario.password):
            usuario.password = gerar_hash(password)
            usuario.store()
        return usuario

    @classmethod
    def _por(cls, coluna: str, valor: str, case_sensitive: bool) -> SystemUser | None:
        if not valor:
            return None
        if not case_sensitive:
            coluna, valor = f"upper({coluna})", valor.upper()
        return TRepository(cls).add_filter(TFilter(coluna, "=", valor, literal=True)).first()

    @classmethod
    def new_from_login(cls, login: str, case_sensitive: bool = True) -> SystemUser | None:
        return cls._por("login", login, case_sensitive)

    @classmethod
    def new_from_custom_code(cls, custom_code: str) -> SystemUser | None:
        return cls._por("custom_code", custom_code, True)

    @classmethod
    def new_from_email(cls, email: str, case_sensitive: bool = True) -> SystemUser | None:
        return cls._por("email", email, case_sensitive)


def _lista(valores: list[Any], como_texto: bool) -> Any:
    return ",".join(str(valor) for valor in valores) if como_texto else valores
