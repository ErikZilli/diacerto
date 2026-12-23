"""Dados com que o sistema nasce: grupos, programas, papéis, unidades e o administrador.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

from app.lib.util.senha import gerar_hash, senha_aleatoria
from app.model.admin.SystemGroup import SystemGroup
from app.model.admin.SystemProgram import SystemProgram
from app.model.admin.SystemRole import SystemRole
from app.model.admin.SystemUnit import SystemUnit
from app.model.admin.SystemUser import SystemUser
from nucleo.database import TTransaction

ADMIN = "admin"
# Nomes, ordem e vínculos do permission.sql da origem. Só o System Auth Log, do fim da lista, é daqui.
GRUPOS = ("Template - Admin", "Template - Users", "Application - Programs")
# (nome, conexão). A conexão só vale com general.multi_database ligado
UNIDADES = (("Unit A", "unit_a"), ("Unit B", "unit_b"))
PAPEIS = ("Role A", "Role B")
# (grupo, nome, classe). A ordem define o id, usado em application.toml. Grupo 0: nenhum, como na origem
PROGRAMAS = (
    (1, "System Administration Dashboard", "SystemAdministrationDashboard"),
    (1, "System Program Form", "SystemProgramForm"),
    (1, "System Program List", "SystemProgramList"),
    (1, "System Group Form", "SystemGroupForm"),
    (1, "System Group List", "SystemGroupList"),
    (1, "System Unit Form", "SystemUnitForm"),
    (1, "System Unit List", "SystemUnitList"),
    (1, "System Role Form", "SystemRoleForm"),
    (1, "System Role List", "SystemRoleList"),
    (1, "System User Form", "SystemUserForm"),
    (1, "System User List", "SystemUserList"),
    (1, "System Preference form", "SystemPreferenceForm"),
    (1, "System Log Dashboard", "SystemLogDashboard"),
    (1, "System Access Log", "SystemAccessLogList"),
    (1, "System ChangeLog View", "SystemChangeLogView"),
    (1, "System Sql Log", "SystemSqlLogList"),
    (1, "System Request Log", "SystemRequestLogList"),
    (1, "System Request Log View", "SystemRequestLogView"),
    (1, "System PHP Error", "SystemPHPErrorLogView"),
    (1, "System Session vars", "SystemSessionVarsView"),
    (1, "System Database Browser", "SystemDatabaseExplorer"),
    (1, "System Table List", "SystemTableList"),
    (1, "System Data Browser", "SystemDataBrowser"),
    (1, "System SQL Panel", "SystemSQLPanel"),
    (1, "System Modules", "SystemModulesCheckView"),
    (1, "System files diff", "SystemFilesDiff"),
    (1, "System Information", "SystemInformationView"),
    (1, "System PHP Info", "SystemPHPInfoView"),
    (2, "Common Page", "CommonPage"),
    (2, "Welcome View", "WelcomeView"),
    (2, "Welcome dashboard", "WelcomeDashboardView"),
    (2, "System Profile View", "SystemProfileView"),
    (2, "System Profile Form", "SystemProfileForm"),
    (2, "System Notification List", "SystemNotificationList"),
    (2, "System Notification Form View", "SystemNotificationFormView"),
    (2, "System Support form", "SystemSupportForm"),
    (2, "System Profile 2FA Form", "SystemProfile2FAForm"),
    (0, "System Unit Users List", "SystemUnitUsersList"),
    (0, "System Unit User Form", "SystemUnitUserForm"),
    (1, "System Wiki list", "SystemWikiList"),
    (1, "System Wiki form", "SystemWikiForm"),
    (1, "System Wiki page picker", "SystemWikiPagePicker"),
    (1, "System Post list", "SystemPostList"),
    (1, "System Post form", "SystemPostForm"),
    (1, "System schedule list", "SystemScheduleList"),
    (1, "System schedule form", "SystemScheduleForm"),
    (1, "System schedule log", "SystemScheduleLogList"),
    (2, "System Message Form", "SystemMessageForm"),
    (2, "System Message List", "SystemMessageList"),
    (2, "System Message Form View", "SystemMessageFormView"),
    (2, "System Documents", "SystemDriveList"),
    (2, "System Folder form", "SystemFolderForm"),
    (2, "System Share folder", "SystemFolderShareForm"),
    (2, "System Share document", "SystemDocumentShareForm"),
    (2, "System Document properties", "SystemDocumentFormWindow"),
    (2, "System Folder properties", "SystemFolderFormView"),
    (2, "System Document upload", "SystemDriveDocumentUploadForm"),
    (2, "Post View list", "SystemPostFeedView"),
    (2, "Post Comment form", "SystemPostCommentForm"),
    (2, "Post Comment list", "SystemPostCommentList"),
    (2, "System Wiki search", "SystemWikiSearchList"),
    (2, "System Wiki view", "SystemWikiView"),
    (2, "System Message Tag form", "SystemMessageTagForm"),
    (2, "System Contacts list", "SystemContactsList"),
    (2, "Text document editor", "SystemTextDocumentEditor"),
    (2, "System document create form", "SystemDriveDocumentCreateForm"),
    (1, "System Auth Log", "SystemAuthLogList"),
)

# Da origem, sem tela aqui: não são gravados. Ficam na lista acima só para os ids não andarem.
# Painel SQL e explorador dariam acesso direto aos dados. O resto não faz falta.
DESATIVADOS = {
    "SystemDatabaseExplorer",
    "SystemTableList",
    "SystemSQLPanel",
    "SystemModulesCheckView",
    "SystemPHPInfoView",
    "WelcomeDashboardView",
}


def semear() -> str | None:
    """Grava os dados iniciais, se ainda não houver nenhum, e devolve a senha criada para o administrador.

    A senha não fica em lugar nenhum além do hash: quem chama mostra uma vez.
    """
    if SystemUser.count() or SystemProgram.count():
        return None
    conn = TTransaction.get()
    assert conn is not None
    grupos = [SystemGroup.create({"name": nome}) for nome in GRUPOS]
    unidades = [SystemUnit.create({"name": nome, "connection_name": banco}) for nome, banco in UNIDADES]
    for nome in PAPEIS:
        SystemRole.create({"name": nome})
    programa = conn.prepare("INSERT INTO system_program (id, name, controller) VALUES (?, ?, ?)")
    acesso = conn.prepare(
        "INSERT INTO system_group_program (id, system_group_id, system_program_id) VALUES (?, ?, ?)"
    )
    acessos = 0
    for id, (grupo, nome, classe) in enumerate(PROGRAMAS, start=1):
        if classe in DESATIVADOS:
            continue
        programa.execute([id, nome, classe])
        if grupo:
            acessos += 1
            acesso.execute([acessos, grupos[grupo - 1].id, id])

    senha = senha_aleatoria()
    inicial = SystemProgram.find_by_controller("WelcomeView")
    assert inicial is not None
    admin = SystemUser.create(
        {
            "name": "Administrador",
            "login": ADMIN,
            "password": gerar_hash(senha),
            "email": "admin@exemplo.com.br",
            "frontpage_id": inicial.id,
            "active": "Y",
        }
    )
    for item in grupos:
        admin.add_system_user_group(item)
    for unidade in unidades:
        admin.add_system_user_unit(unidade)
    return senha
