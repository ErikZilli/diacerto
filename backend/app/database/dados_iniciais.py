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
GRUPOS = ("Administração", "Usuários", "Aplicação")
UNIDADES = ("Unidade A", "Unidade B")
PAPEIS = ("Papel A", "Papel B")
# (grupo, nome, classe). A ordem define o id, usado em application.toml. Grupo 0: nenhum, como na origem
PROGRAMAS = (
    (1, "Painel da administração", "SystemAdministrationDashboard"),
    (1, "Programa (cadastro)", "SystemProgramForm"),
    (1, "Programas", "SystemProgramList"),
    (1, "Grupo (cadastro)", "SystemGroupForm"),
    (1, "Grupos", "SystemGroupList"),
    (1, "Unidade (cadastro)", "SystemUnitForm"),
    (1, "Unidades", "SystemUnitList"),
    (1, "Papel (cadastro)", "SystemRoleForm"),
    (1, "Papéis", "SystemRoleList"),
    (1, "Usuário (cadastro)", "SystemUserForm"),
    (1, "Usuários", "SystemUserList"),
    (1, "Preferências", "SystemPreferenceForm"),
    (1, "Painel de logs", "SystemLogDashboard"),
    (1, "Log de acesso", "SystemAccessLogList"),
    (1, "Log de alterações", "SystemChangeLogView"),
    (1, "Log de SQL", "SystemSqlLogList"),
    (1, "Log de requisições", "SystemRequestLogList"),
    (1, "Requisição (detalhe)", "SystemRequestLogView"),
    (1, "Log de erros", "SystemPHPErrorLogView"),
    (1, "Variáveis da sessão", "SystemSessionVarsView"),
    (1, "Explorador do banco", "SystemDatabaseExplorer"),
    (1, "Tabelas do banco", "SystemTableList"),
    (1, "Dados do banco", "SystemDataBrowser"),
    (1, "Painel SQL", "SystemSQLPanel"),
    (1, "Módulos do servidor", "SystemModulesCheckView"),
    (1, "Arquivos alterados", "SystemFilesDiff"),
    (1, "Informações do servidor", "SystemInformationView"),
    (1, "Informações do PHP", "SystemPHPInfoView"),
    (2, "Página comum", "CommonPage"),
    (2, "Boas-vindas", "WelcomeView"),
    (2, "Painel de boas-vindas", "WelcomeDashboardView"),
    (2, "Meu perfil", "SystemProfileView"),
    (2, "Meu perfil (edição)", "SystemProfileForm"),
    (2, "Notificações", "SystemNotificationList"),
    (2, "Notificação (detalhe)", "SystemNotificationFormView"),
    (2, "Suporte", "SystemSupportForm"),
    (2, "Verificação em duas etapas", "SystemProfile2FAForm"),
    (0, "Usuários da unidade", "SystemUnitUsersList"),
    (0, "Usuário da unidade (cadastro)", "SystemUnitUserForm"),
    (1, "Gestão de páginas", "SystemWikiList"),
    (1, "Página (cadastro)", "SystemWikiForm"),
    (1, "Seletor de páginas", "SystemWikiPagePicker"),
    (1, "Gestão de notícias", "SystemPostList"),
    (1, "Notícia (cadastro)", "SystemPostForm"),
    (1, "Agendamentos", "SystemScheduleList"),
    (1, "Agendamento (cadastro)", "SystemScheduleForm"),
    (1, "Log de agendamentos", "SystemScheduleLogList"),
    (2, "Mensagem (envio)", "SystemMessageForm"),
    (2, "Mensagens", "SystemMessageList"),
    (2, "Mensagem (detalhe)", "SystemMessageFormView"),
    (2, "Documentos", "SystemDriveList"),
    (2, "Pasta (cadastro)", "SystemFolderForm"),
    (2, "Compartilhar pasta", "SystemFolderShareForm"),
    (2, "Compartilhar documento", "SystemDocumentShareForm"),
    (2, "Propriedades do documento", "SystemDocumentFormWindow"),
    (2, "Propriedades da pasta", "SystemFolderFormView"),
    (2, "Envio de documento", "SystemDriveDocumentUploadForm"),
    (2, "Notícias", "SystemPostFeedView"),
    (2, "Comentário (envio)", "SystemPostCommentForm"),
    (2, "Comentários", "SystemPostCommentList"),
    (2, "Busca de páginas", "SystemWikiSearchList"),
    (2, "Página", "SystemWikiView"),
    (2, "Marcadores da mensagem", "SystemMessageTagForm"),
    (2, "Contatos", "SystemContactsList"),
    (2, "Editor de texto", "SystemTextDocumentEditor"),
    (2, "Novo documento", "SystemDriveDocumentCreateForm"),
    (1, "Log de segurança", "SystemAuthLogList"),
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
    "SystemSupportForm",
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
    unidades = [SystemUnit.create({"name": nome}) for nome in UNIDADES]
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
