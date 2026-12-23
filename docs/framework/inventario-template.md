# Inventário do template de origem

Arquivo por arquivo do template Adianti 8.7: onde está aqui, por que ficou de fora ou se ainda falta. Os recursos de tela estão em [paridade-funcional.md](paridade-funcional.md), e os métodos em [mapa-de-classes.md](mapa-de-classes.md).

`Portado` quer dizer que o que o arquivo faz existe aqui, nem sempre com o mesmo nome.

| Parte | Arquivos | Portado | Fora de propósito | Falta |
|---|---:|---:|---:|---:|
| Classes e configuração: os .php de `app/` | 162 | 149 | 13 | 0 |
| Modelos: `app/resources` | 35 | 34 | 1 | 0 |
| Visual: `app/templates/adminbs5` | 59 | 58 | 1 | 0 |
| Entradas, menus e exemplos da raiz | 30 | 25 | 5 | 0 |
| Outros arquivos de `app/` | 8 | 7 | 1 | 0 |
| **Total** | **294** | **273** | **21** | **0** |

## Classes e configuração: os .php de `app/`

| Origem | Situação | Aqui, ou o motivo |
|---|---|---|
| `app/config/application.php` | Portado | `app/config/application.toml` |
| `app/config/communication.php` | Portado | `app/config/communication.toml` |
| `app/config/framework_hashes.php` | Portado | o arquivo é gerado: `service/system/AdiantiFileHashGeneratorService.py` e `control/admin/SystemFilesDiff.py` |
| `app/config/log.php` | Portado | `app/config/log.toml` |
| `app/config/palettes.php` | Portado | `app/config/application.toml`, seção `palettes` |
| `app/config/permission.php` | Portado | `app/config/permission.toml` |
| `app/config/sample.php` | Portado | `app/config/sample.toml` |
| `app/config/unit_a.php` | Fora de propósito | Exemplo de conexão com banco de exemplo. O modelo é `config/sample.toml` |
| `app/config/unit_b.php` | Fora de propósito | Igual ao `unit_a.php` |
| `app/config/unit_database.php` | Portado | `app/config/unit_database.toml` |
| `app/control/admin/EmptyPage.php` | Portado | `app/control/admin/EmptyPage.py` |
| `app/control/admin/LoginForm.php` | Portado | `app/control/admin/LoginForm.py` |
| `app/control/admin/SystemAdministrationDashboard.php` | Portado | `app/control/admin/SystemAdministrationDashboard.py` |
| `app/control/admin/SystemContactsList.php` | Portado | `app/control/admin/SystemContactsList.py` |
| `app/control/admin/SystemDatabaseExplorer.php` | Fora de propósito | Segurança: abriria o banco inteiro por cima das permissões. `SystemDataBrowser` só lê e esconde o que é sigiloso |
| `app/control/admin/SystemDataBrowser.php` | Portado | `app/control/admin/SystemDataBrowser.py` |
| `app/control/admin/SystemFilesDiff.php` | Portado | `app/control/admin/SystemFilesDiff.py` |
| `app/control/admin/SystemGroupForm.php` | Portado | `app/control/admin/SystemGroupForm.py` |
| `app/control/admin/SystemGroupList.php` | Portado | `app/control/admin/SystemGroupList.py` |
| `app/control/admin/SystemInformationView.php` | Portado | `app/control/admin/SystemInformationView.py` |
| `app/control/admin/SystemModulesCheckView.php` | Fora de propósito | Só existe em PHP. O equivalente é `control/admin/SystemInformationView.py` |
| `app/control/admin/SystemPasswordRenewalForm.php` | Portado | `app/control/admin/SystemPasswordRenewalForm.py` |
| `app/control/admin/SystemPasswordResetForm.php` | Portado | `app/control/admin/SystemPasswordResetForm.py` |
| `app/control/admin/SystemPermissionController.php` | Portado | `app/control/admin/SystemPermissionController.py` |
| `app/control/admin/SystemPHPErrorLogView.php` | Portado | `app/control/admin/SystemPHPErrorLogView.py` |
| `app/control/admin/SystemPHPInfoView.php` | Fora de propósito | Só existe em PHP. O equivalente é `control/admin/SystemInformationView.py` |
| `app/control/admin/SystemPreferenceForm.php` | Portado | `app/control/admin/SystemPreferenceForm.py` |
| `app/control/admin/SystemProfile2FAForm.php` | Portado | `app/control/admin/SystemProfile2FAForm.py` |
| `app/control/admin/SystemProfileForm.php` | Portado | `app/control/admin/SystemProfileForm.py` |
| `app/control/admin/SystemProfileView.php` | Portado | `app/control/admin/SystemProfileView.py` |
| `app/control/admin/SystemProgramForm.php` | Portado | `app/control/admin/SystemProgramForm.py` |
| `app/control/admin/SystemProgramList.php` | Portado | `app/control/admin/SystemProgramList.py` |
| `app/control/admin/SystemRegistrationForm.php` | Portado | `app/control/admin/SystemRegistrationForm.py` |
| `app/control/admin/SystemRequestPasswordResetForm.php` | Portado | `app/control/admin/SystemRequestPasswordResetForm.py` |
| `app/control/admin/SystemRoleForm.php` | Portado | `app/control/admin/SystemRoleForm.py` |
| `app/control/admin/SystemRoleList.php` | Portado | `app/control/admin/SystemRoleList.py` |
| `app/control/admin/SystemSQLPanel.php` | Fora de propósito | Segurança: rodaria qualquer comando no banco, por cima das permissões e dos logs |
| `app/control/admin/SystemSupportForm.php` | Portado | `app/control/admin/SystemSupportForm.py` |
| `app/control/admin/SystemTableList.php` | Fora de propósito | Segurança: abriria o banco inteiro por cima das permissões. `SystemDataBrowser` só lê e esconde o que é sigiloso |
| `app/control/admin/SystemUnitForm.php` | Portado | `app/control/admin/SystemUnitForm.py` |
| `app/control/admin/SystemUnitList.php` | Portado | `app/control/admin/SystemUnitList.py` |
| `app/control/admin/SystemUnitUserForm.php` | Portado | `app/control/admin/SystemUnitUserForm.py` |
| `app/control/admin/SystemUnitUsersList.php` | Portado | `app/control/admin/SystemUnitUsersList.py` |
| `app/control/admin/SystemUserForm.php` | Portado | `app/control/admin/SystemUserForm.py` |
| `app/control/admin/SystemUserList.php` | Portado | `app/control/admin/SystemUserList.py` |
| `app/control/CommonPage.php` | Portado | `app/control/CommonPage.py` |
| `app/control/communication/documents/SystemDocumentFormWindow.php` | Portado | `app/control/communication/documents/SystemDocumentFormWindow.py` |
| `app/control/communication/documents/SystemDocumentShareForm.php` | Portado | `app/control/communication/documents/SystemDocumentShareForm.py` |
| `app/control/communication/documents/SystemDriveDocumentCreateForm.php` | Portado | `app/control/communication/documents/SystemDriveDocumentCreateForm.py` |
| `app/control/communication/documents/SystemDriveDocumentUploadForm.php` | Portado | `app/control/communication/documents/SystemDriveDocumentUploadForm.py` |
| `app/control/communication/documents/SystemDriveList.php` | Portado | `app/control/communication/documents/SystemDriveList.py` |
| `app/control/communication/documents/SystemFolderForm.php` | Portado | `app/control/communication/documents/SystemFolderForm.py` |
| `app/control/communication/documents/SystemFolderFormView.php` | Portado | `app/control/communication/documents/SystemFolderFormView.py` |
| `app/control/communication/documents/SystemFolderShareForm.php` | Portado | `app/control/communication/documents/SystemFolderShareForm.py` |
| `app/control/communication/documents/SystemTextDocumentEditor.php` | Portado | `app/control/communication/documents/SystemTextDocumentEditor.py` |
| `app/control/communication/messages/SystemMessageDropdown.php` | Portado | `app/control/communication/messages/SystemMessageDropdown.py` |
| `app/control/communication/messages/SystemMessageForm.php` | Portado | `app/control/communication/messages/SystemMessageForm.py` |
| `app/control/communication/messages/SystemMessageFormView.php` | Portado | `app/control/communication/messages/SystemMessageFormView.py` |
| `app/control/communication/messages/SystemMessageList.php` | Portado | `app/control/communication/messages/SystemMessageList.py` |
| `app/control/communication/messages/SystemMessageTagForm.php` | Portado | `app/control/communication/messages/SystemMessageTagForm.py` |
| `app/control/communication/pages/SystemWikiForm.php` | Portado | `app/control/communication/pages/SystemWikiForm.py` |
| `app/control/communication/pages/SystemWikiList.php` | Portado | `app/control/communication/pages/SystemWikiList.py` |
| `app/control/communication/pages/SystemWikiPagePicker.php` | Portado | `app/control/communication/pages/SystemWikiPagePicker.py` |
| `app/control/communication/pages/SystemWikiSearchList.php` | Portado | `app/control/communication/pages/SystemWikiSearchList.py` |
| `app/control/communication/pages/SystemWikiView.php` | Portado | `app/control/communication/pages/SystemWikiView.py` |
| `app/control/communication/posts/SystemPostCommentForm.php` | Portado | `app/control/communication/posts/SystemPostCommentForm.py` |
| `app/control/communication/posts/SystemPostCommentList.php` | Portado | `app/control/communication/posts/SystemPostCommentList.py` |
| `app/control/communication/posts/SystemPostFeedView.php` | Portado | `app/control/communication/posts/SystemPostFeedView.py` |
| `app/control/communication/posts/SystemPostForm.php` | Portado | `app/control/communication/posts/SystemPostForm.py` |
| `app/control/communication/posts/SystemPostList.php` | Portado | `app/control/communication/posts/SystemPostList.py` |
| `app/control/communication/schedule/SystemScheduleForm.php` | Portado | `app/control/communication/schedule/SystemScheduleForm.py` |
| `app/control/communication/schedule/SystemScheduleList.php` | Portado | `app/control/communication/schedule/SystemScheduleList.py` |
| `app/control/communication/SystemNotificationDropdown.php` | Portado | `app/control/communication/SystemNotificationDropdown.py` |
| `app/control/communication/SystemNotificationFormView.php` | Portado | `app/control/communication/SystemNotificationFormView.py` |
| `app/control/communication/SystemNotificationList.php` | Portado | `app/control/communication/SystemNotificationList.py` |
| `app/control/log/SystemAccessLogList.php` | Portado | `app/control/log/SystemAccessLogList.py` |
| `app/control/log/SystemChangeLogView.php` | Portado | `app/control/log/SystemChangeLogView.py` |
| `app/control/log/SystemLogDashboard.php` | Portado | `app/control/log/SystemLogDashboard.py` |
| `app/control/log/SystemRequestLogList.php` | Portado | `app/control/log/SystemRequestLogList.py` |
| `app/control/log/SystemRequestLogView.php` | Portado | `app/control/log/SystemRequestLogView.py` |
| `app/control/log/SystemScheduleLogList.php` | Portado | `app/control/log/SystemScheduleLogList.py` |
| `app/control/log/SystemSessionVarsView.php` | Portado | `app/control/log/SystemSessionVarsView.py` |
| `app/control/log/SystemSqlLogList.php` | Portado | `app/control/log/SystemSqlLogList.py` |
| `app/control/public/PublicView.php` | Portado | `app/control/public/PublicView.py` |
| `app/control/public/SystemConcurrentAccessView.php` | Portado | `app/control/public/SystemConcurrentAccessView.py` |
| `app/control/public/SystemInvalidAccessView.php` | Portado | `app/control/public/SystemInvalidAccessView.py` |
| `app/control/SearchBox.php` | Portado | `app/control/SearchBox.py` |
| `app/control/WelcomeView.php` | Portado | `app/control/WelcomeView.py` |
| `app/lib/menu/AdiantiMenuBuilder.php` | Portado | `app/lib/menu/AdiantiMenuBuilder.py` |
| `app/lib/menu/AdiantiNavBarParser.php` | Portado | `app/lib/menu/AdiantiNavBarParser.py` |
| `app/lib/util/AdiantiRouteTranslator.php` | Portado | `app/lib/util/AdiantiRouteTranslator.py` |
| `app/lib/util/AdiantiTemplateTranslator.php` | Portado | `app/lib/util/AdiantiTemplateTranslator.py` |
| `app/lib/util/ApplicationTranslator.php` | Portado | `app/lib/util/ApplicationTranslator.py` |
| `app/lib/util/MailService.php` | Portado | `app/lib/util/MailService.py` |
| `app/lib/util/RecaptchaTools.php` | Fora de propósito | Depende de serviço externo. O bloqueio por tentativas (`SystemLoginAttemptService`) ocupa o lugar |
| `app/lib/util/TApplicationFileSessionHandler.php` | Fora de propósito | A sessão já é do Núcleo (`lib/nucleo/registry/tsession.py`) |
| `app/lib/util/TMail.php` | Portado | `app/lib/util/TMail.py` |
| `app/lib/validator/TDateValidator.php` | Portado | `app/lib/validator/TDateValidator.py` |
| `app/lib/validator/TStrongPasswordValidator.php` | Portado | `app/lib/validator/TStrongPasswordValidator.py` |
| `app/lib/widget/TAccordion.php` | Portado | `lib/nucleo/widget/container/taccordion.py` |
| `app/model/admin/SystemGroup.php` | Portado | `app/model/admin/SystemGroup.py` |
| `app/model/admin/SystemGroupProgram.php` | Portado | `app/model/admin/SystemGroupProgram.py` |
| `app/model/admin/SystemPermission.php` | Portado | `app/model/admin/SystemPermission.py` |
| `app/model/admin/SystemPreference.php` | Portado | `app/model/admin/SystemPreference.py` |
| `app/model/admin/SystemProgram.php` | Portado | `app/model/admin/SystemProgram.py` |
| `app/model/admin/SystemProgramMethodRole.php` | Portado | `app/model/admin/SystemProgramMethodRole.py` |
| `app/model/admin/SystemRole.php` | Portado | `app/model/admin/SystemRole.py` |
| `app/model/admin/SystemUnit.php` | Portado | `app/model/admin/SystemUnit.py` |
| `app/model/admin/SystemUser.php` | Portado | `app/model/admin/SystemUser.py` |
| `app/model/admin/SystemUserGroup.php` | Portado | `app/model/admin/SystemUserGroup.py` |
| `app/model/admin/SystemUserOldPassword.php` | Portado | `app/model/admin/SystemUserOldPassword.py` |
| `app/model/admin/SystemUserProgram.php` | Portado | `app/model/admin/SystemUserProgram.py` |
| `app/model/admin/SystemUserRole.php` | Portado | `app/model/admin/SystemUserRole.py` |
| `app/model/admin/SystemUserUnit.php` | Portado | `app/model/admin/SystemUserUnit.py` |
| `app/model/communication/documents/SystemDocument.php` | Portado | `app/model/communication/documents/SystemDocument.py` |
| `app/model/communication/documents/SystemDocumentBookmark.php` | Portado | `app/model/communication/documents/SystemDocumentBookmark.py` |
| `app/model/communication/documents/SystemDocumentGroup.php` | Portado | `app/model/communication/documents/SystemDocumentGroup.py` |
| `app/model/communication/documents/SystemDocumentUser.php` | Portado | `app/model/communication/documents/SystemDocumentUser.py` |
| `app/model/communication/documents/SystemFolder.php` | Portado | `app/model/communication/documents/SystemFolder.py` |
| `app/model/communication/documents/SystemFolderBookmark.php` | Portado | `app/model/communication/documents/SystemFolderBookmark.py` |
| `app/model/communication/documents/SystemFolderGroup.php` | Portado | `app/model/communication/documents/SystemFolderGroup.py` |
| `app/model/communication/documents/SystemFolderUser.php` | Portado | `app/model/communication/documents/SystemFolderUser.py` |
| `app/model/communication/messages/SystemMessage.php` | Portado | `app/model/communication/messages/SystemMessage.py` |
| `app/model/communication/messages/SystemMessageTag.php` | Portado | `app/model/communication/messages/SystemMessageTag.py` |
| `app/model/communication/pages/SystemWikiPage.php` | Portado | `app/model/communication/pages/SystemWikiPage.py` |
| `app/model/communication/pages/SystemWikiShareGroup.php` | Portado | `app/model/communication/pages/SystemWikiShareGroup.py` |
| `app/model/communication/pages/SystemWikiTag.php` | Portado | `app/model/communication/pages/SystemWikiTag.py` |
| `app/model/communication/posts/SystemPost.php` | Portado | `app/model/communication/posts/SystemPost.py` |
| `app/model/communication/posts/SystemPostComment.php` | Portado | `app/model/communication/posts/SystemPostComment.py` |
| `app/model/communication/posts/SystemPostLike.php` | Portado | `app/model/communication/posts/SystemPostLike.py` |
| `app/model/communication/posts/SystemPostShareGroup.php` | Portado | `app/model/communication/posts/SystemPostShareGroup.py` |
| `app/model/communication/posts/SystemPostTag.php` | Portado | `app/model/communication/posts/SystemPostTag.py` |
| `app/model/communication/schedule/SystemSchedule.php` | Portado | `app/model/communication/schedule/SystemSchedule.py` |
| `app/model/communication/SystemNotification.php` | Portado | `app/model/communication/SystemNotification.py` |
| `app/model/log/SystemAccessLog.php` | Portado | `app/model/log/SystemAccessLog.py` |
| `app/model/log/SystemAccessNotificationLog.php` | Portado | `app/model/log/SystemAccessNotificationLog.py` |
| `app/model/log/SystemChangeLog.php` | Portado | `app/model/log/SystemChangeLog.py` |
| `app/model/log/SystemChangeLogTrait.php` | Portado | `app/model/log/SystemChangeLogTrait.py` |
| `app/model/log/SystemRequestLog.php` | Portado | `app/model/log/SystemRequestLog.py` |
| `app/model/log/SystemScheduleLog.php` | Portado | `app/model/log/SystemScheduleLog.py` |
| `app/model/log/SystemSqlLog.php` | Portado | `app/model/log/SystemSqlLog.py` |
| `app/service/auth/ApplicationAuthenticationRestService.php` | Portado | `app/service/auth/ApplicationAuthenticationRestService.py` |
| `app/service/auth/ApplicationAuthenticationService.php` | Portado | `app/service/auth/ApplicationAuthenticationService.py` |
| `app/service/auth/LdapAuthenticationService.php` | Fora de propósito | Depende de um servidor LDAP. Outra autenticação se liga por `permission.auth_service` |
| `app/service/auth/RecaptchaServices.php` | Fora de propósito | Depende de serviço externo, igual ao `RecaptchaTools` |
| `app/service/cli/MyExampleService.php` | Fora de propósito | Exemplo com o corpo todo comentado. O exemplo daqui é o `MyExampleJob.py` |
| `app/service/jobs/MyExampleJob.php` | Portado | `app/service/jobs/MyExampleJob.py` |
| `app/service/log/SystemAccessLogService.php` | Portado | `app/service/log/SystemAccessLogService.py` |
| `app/service/log/SystemAccessNotificationLogService.php` | Portado | `app/service/log/SystemAccessNotificationLogService.py` |
| `app/service/log/SystemChangeLogService.php` | Portado | `app/service/log/SystemChangeLogService.py` |
| `app/service/log/SystemRequestLogService.php` | Portado | `app/service/log/SystemRequestLogService.py` |
| `app/service/log/SystemSqlLogService.php` | Portado | `app/service/log/SystemSqlLogService.py` |
| `app/service/rest/RecordServiceExample.php` | Portado | `app/service/rest/RecordServiceExample.py` |
| `app/service/system/AdiantiFileHashGeneratorService.php` | Portado | `app/service/system/AdiantiFileHashGeneratorService.py` |
| `app/service/system/SystemDatabaseInformationService.php` | Portado | `app/service/system/SystemDatabaseInformationService.py` |
| `app/service/system/SystemDocumentDownloaderService.php` | Portado | `lib/nucleo/core/arquivos.py` e `/engine/download`: endereço assinado, no lugar de um caminho qualquer |
| `app/service/system/SystemDocumentUploaderService.php` | Portado | `app/service/system/SystemDocumentUploaderService.py` |
| `app/service/system/SystemHookService.php` | Portado | `app/service/system/SystemHookService.py` |
| `app/service/system/SystemPermissionService.php` | Portado | `app/service/system/SystemPermissionService.py` |
| `app/service/system/SystemProgramService.php` | Portado | `app/service/system/SystemProgramService.py` |
| `app/service/system/SystemScheduleService.php` | Portado | `app/service/system/SystemScheduleService.py` |
| `app/service/system/SystemTemplateMigrationJob.php` | Fora de propósito | As migrações numeradas (`app/database/migracoes`) fazem isso |

## Modelos: `app/resources`

| Origem | Situação | Aqui, ou o motivo |
|---|---|---|
| `app/resources/checkbox.html` | Portado | `lib/nucleo/widget/form/tcheck_group.py` |
| `app/resources/diff.html` | Portado | `app/control/admin/SystemFilesDiff.py` |
| `app/resources/google_bar_chart.html` | Portado | `app/lib/util/GoogleChart.py`, com os gráficos do Núcleo |
| `app/resources/google_column_chart.html` | Portado | `app/lib/util/GoogleChart.py`, com os gráficos do Núcleo |
| `app/resources/google_line_chart.html` | Portado | `app/lib/util/GoogleChart.py`, com os gráficos do Núcleo |
| `app/resources/google_pie_chart.html` | Portado | `app/lib/util/GoogleChart.py`, com os gráficos do Núcleo |
| `app/resources/info-box.html` | Portado | `app/resources/info-box.html` |
| `app/resources/jumbotron.html` | Portado | `app/resources/jumbotron.html` |
| `app/resources/list_group.html` | Portado | `app/resources/list_group.html` |
| `app/resources/page_sample.html` | Portado | `app/resources/page_sample.html` |
| `app/resources/public.html` | Portado | `app/control/public/PublicView.py` |
| `app/resources/recaptcha.html` | Fora de propósito | Igual ao `RecaptchaTools` |
| `app/resources/report.html` | Portado | `app/resources/report.html` e `lib/util/ApplicationReport.py` |
| `app/resources/styles-print-bundle.css` | Portado | `app/resources/styles-print.css`, um só arquivo, embutido no documento |
| `app/resources/styles-print-slim.css` | Portado | `app/resources/styles-print.css`, um só arquivo, embutido no documento |
| `app/resources/styles-print.css` | Portado | `app/resources/styles-print.css` |
| `app/resources/styles-print.html` | Portado | `app/resources/styles-print.css`, um só arquivo, embutido no documento |
| `app/resources/system/admin/access_notification.html` | Portado | `app/resources/system/admin/access_notification.html` |
| `app/resources/system/admin/contact.html` | Portado | `app/control/admin/SystemContactsList.py` |
| `app/resources/system/admin/dashboard.html` | Portado | `app/control/admin/SystemAdministrationDashboard.py` |
| `app/resources/system/admin/notification_view.html` | Portado | `app/control/communication/SystemNotificationFormView.py` |
| `app/resources/system/admin/profile.html` | Portado | `app/control/admin/SystemProfileView.py` |
| `app/resources/system/admin/reset_password.html` | Portado | `app/resources/system/admin/reset_password.html` |
| `app/resources/system/admin/unit_users.html` | Portado | `app/resources/system/admin/unit_users.html` |
| `app/resources/system/circle.html` | Portado | `app/control/admin/SystemInformationView.py`, com o `TPieChart` |
| `app/resources/system/database/browser.html` | Portado | `app/control/admin/SystemDataBrowser.py` |
| `app/resources/system/docs/drive.html` | Portado | `app/control/communication/documents/SystemDriveList.py` |
| `app/resources/system/docs/file_item.html` | Portado | `app/control/communication/documents/SystemDriveList.py` |
| `app/resources/system/inbox/message_folders.html` | Portado | `app/control/communication/messages/SystemMessageList.py` |
| `app/resources/system/inbox/message_form_view.html` | Portado | `app/control/communication/messages/SystemMessageFormView.py` |
| `app/resources/system/inbox/message_tags.html` | Portado | `app/control/communication/messages/SystemMessageList.py` |
| `app/resources/system/log/dashboard.html` | Portado | `app/control/log/SystemLogDashboard.py` |
| `app/resources/system/public/concurrent_access.html` | Portado | `app/control/public/SystemConcurrentAccessView.py` |
| `app/resources/system/public/invalid_access.html` | Portado | `app/control/public/SystemInvalidAccessView.py` |
| `app/resources/welcome.html` | Portado | `app/resources/welcome.html` |

## Visual: `app/templates/adminbs5`

| Origem | Situação | Aqui, ou o motivo |
|---|---|---|
| `app/templates/adminbs5/css/0-root.css` | Portado | `lib/nucleo-react/estilos/base.css` |
| `app/templates/adminbs5/css/blockquote.css` | Portado | `lib/nucleo-react/estilos/modelos.css` |
| `app/templates/adminbs5/css/buttons.css` | Portado | `lib/nucleo-react/estilos/componentes.css` |
| `app/templates/adminbs5/css/calendar.css` | Portado | `lib/nucleo-react/estilos/pecas.css` |
| `app/templates/adminbs5/css/cards.css` | Portado | `lib/nucleo-react/estilos/componentes.css` |
| `app/templates/adminbs5/css/colors.css` | Portado | `lib/nucleo-react/estilos/base.css` |
| `app/templates/adminbs5/css/contacts.css` | Portado | `lib/nucleo-react/estilos/comunicacao.css` |
| `app/templates/adminbs5/css/dashboard.css` | Portado | `lib/nucleo-react/estilos/componentes.css` |
| `app/templates/adminbs5/css/database.css` | Portado | `lib/nucleo-react/estilos/componentes.css` |
| `app/templates/adminbs5/css/datagrids.css` | Portado | `lib/nucleo-react/estilos/componentes.css` |
| `app/templates/adminbs5/css/dialogs.css` | Portado | `lib/nucleo-react/estilos/componentes.css` |
| `app/templates/adminbs5/css/docs.css` | Portado | `lib/nucleo-react/estilos/comunicacao.css` |
| `app/templates/adminbs5/css/dropdown.css` | Portado | `lib/nucleo-react/estilos/componentes.css` |
| `app/templates/adminbs5/css/fonts.css` | Portado | `lib/nucleo-react/estilos/base.css` |
| `app/templates/adminbs5/css/footer.css` | Portado | `lib/nucleo-react/estilos/casca.css` |
| `app/templates/adminbs5/css/forms.css` | Portado | `lib/nucleo-react/estilos/componentes.css` |
| `app/templates/adminbs5/css/globals.css` | Portado | `lib/nucleo-react/estilos/base.css` |
| `app/templates/adminbs5/css/iconview.css` | Portado | `lib/nucleo-react/estilos/pecas.css` |
| `app/templates/adminbs5/css/inline.css` | Portado | `lib/nucleo-react/estilos/base.css` |
| `app/templates/adminbs5/css/kanban.css` | Portado | `lib/nucleo-react/estilos/pecas.css` |
| `app/templates/adminbs5/css/labels.css` | Portado | `lib/nucleo-react/estilos/base.css` |
| `app/templates/adminbs5/css/layout.css` | Portado | `lib/nucleo-react/estilos/casca.css` |
| `app/templates/adminbs5/css/mailbox.css` | Portado | `lib/nucleo-react/estilos/comunicacao.css` |
| `app/templates/adminbs5/css/mobile.css` | Portado | `lib/nucleo-react/estilos/casca.css` |
| `app/templates/adminbs5/css/modals.css` | Portado | `lib/nucleo-react/estilos/componentes.css` |
| `app/templates/adminbs5/css/navbar.css` | Portado | `lib/nucleo-react/estilos/casca.css` |
| `app/templates/adminbs5/css/pagetabs.css` | Portado | `lib/nucleo-react/estilos/casca.css` |
| `app/templates/adminbs5/css/popover.css` | Portado | `lib/nucleo-react/estilos/pecas.css` |
| `app/templates/adminbs5/css/posts.css` | Portado | `lib/nucleo-react/estilos/comunicacao.css` |
| `app/templates/adminbs5/css/progress.css` | Portado | `lib/nucleo-react/estilos/pecas.css` |
| `app/templates/adminbs5/css/select2.css` | Portado | `lib/nucleo-react/estilos/pecas.css` |
| `app/templates/adminbs5/css/sidebar.css` | Portado | `lib/nucleo-react/estilos/casca.css` |
| `app/templates/adminbs5/css/summernote.css` | Portado | `lib/nucleo-react/estilos/pecas.css` |
| `app/templates/adminbs5/css/tippy.css` | Portado | `lib/nucleo-react/estilos/pecas.css` |
| `app/templates/adminbs5/css/toggler.css` | Portado | `lib/nucleo-react/estilos/casca.css` |
| `app/templates/adminbs5/css/wiki.css` | Portado | `lib/nucleo-react/estilos/comunicacao.css` |
| `app/templates/adminbs5/css/windows.css` | Portado | `lib/nucleo-react/estilos/componentes.css` |
| `app/templates/adminbs5/custom.css` | Portado | `public/temas/custom.css` |
| `app/templates/adminbs5/iframe.html` | Portado | `lib/nucleo-react/casca/Casca.tsx`, página em quadro |
| `app/templates/adminbs5/js/theme.js` | Portado | `lib/nucleo-react/casca/Casca.tsx`, `Menu.tsx`, `PaginasEmAbas.tsx` e `tema.ts`, na mesma pasta |
| `app/templates/adminbs5/layout-basic.html` | Fora de propósito | Versão reduzida do `layout.html`. As opções do `application.toml` desligam cada peça |
| `app/templates/adminbs5/layout.html` | Portado | `lib/nucleo-react/casca/Casca.tsx` |
| `app/templates/adminbs5/libraries.html` | Portado | `lib/nucleo-react/main.tsx`, com tudo empacotado e nada de fora |
| `app/templates/adminbs5/login.html` | Portado | `app/control/admin/LoginForm.py` e `app/lib/control/admin/entrada.py` |
| `app/templates/adminbs5/public.html` | Portado | `lib/nucleo-react/casca/Casca.tsx`, com `menu-public.xml` |
| `app/templates/adminbs5/theme.css` | Portado | `lib/nucleo-react/estilos/base.css` |
| `app/templates/adminbs5/VERSION` | Portado | `pyproject.toml` |
| `app/templates/adminbs5/fonts/ (12 arquivos)` | Portado | `@fontsource-variable/source-sans-3` |

## Entradas, menus e exemplos da raiz

| Origem | Situação | Aqui, ou o motivo |
|---|---|---|
| `LICENSE` | Portado | `LICENSE-ORIGEM` |
| `cmd.php` | Portado | `comando.py` |
| `composer.json` | Fora de propósito | Dependências do PHP. Aqui: `pyproject.toml` e `package.json` |
| `composer.lock` | Fora de propósito | Igual ao `composer.json` |
| `download.php` | Portado | `lib/nucleo/core/arquivos.py`, rota `/engine/download` |
| `engine.php` | Portado | `lib/nucleo/engine/app.py`, rota `/engine` |
| `favicon.png` | Portado | `public/marca.svg` |
| `htaccess-dist` | Portado | `app/config/routes.toml` e `lib/util/AdiantiRouteTranslator.py`. As rotas de REST ficam em `/rest?class=...` |
| `index.php` | Portado | `servidor.py`, que entrega a casca |
| `init.php` | Portado | `partida.py` |
| `manifest.json` | Portado | `public/manifest.json` |
| `menu-basic.xml` | Fora de propósito | Exemplo de menu curto. O menu é o `menu.xml` |
| `menu-bottom-public.xml` | Portado | `menu-bottom-public.xml` |
| `menu-bottom.xml` | Portado | vazio na origem. Se existir na raiz, a casca lê |
| `menu-public.xml` | Portado | `menu-public.xml` |
| `menu-top-public.xml` | Portado | `menu-top-public.xml` |
| `menu-top.xml` | Portado | `menu-top.xml` |
| `menu.xml` | Portado | `menu.xml` |
| `rest-secure.php.dist` | Portado | `lib/nucleo/engine/rest.py`, rota `/rest` |
| `rest.php.dist` | Fora de propósito | Atende sem conferir quem pede. Só a versão com autenticação foi portada |
| `rest/get-token.php` | Portado | Exemplo de cliente em PHP. Aqui: `tests/test_app_rest.py` e o README |
| `rest/jwt.php` | Portado | Exemplo de cliente em PHP. Aqui: `tests/test_app_rest.py` e o README |
| `rest/request.php` | Portado | Exemplo de cliente em PHP. Aqui: `tests/test_app_rest.py` e o README |
| `rest/rest-method.php` | Portado | Exemplo de cliente em PHP. Aqui: `tests/test_app_rest.py` e o README |
| `rest/user-create.php` | Portado | Exemplo de cliente em PHP. Aqui: `tests/test_app_rest.py` e o README |
| `rest/user-delete.php` | Portado | Exemplo de cliente em PHP. Aqui: `tests/test_app_rest.py` e o README |
| `rest/user-get.php` | Portado | Exemplo de cliente em PHP. Aqui: `tests/test_app_rest.py` e o README |
| `rest/user-list.php` | Portado | Exemplo de cliente em PHP. Aqui: `tests/test_app_rest.py` e o README |
| `rest/user-update.php` | Portado | Exemplo de cliente em PHP. Aqui: `tests/test_app_rest.py` e o README |
| `soap.php.dist` | Fora de propósito | SOAP: nenhum cliente usa. O REST cobre a integração |

## Outros arquivos de `app/`

| Origem | Situação | Aqui, ou o motivo |
|---|---|---|
| `app/config/ldap.ini` | Fora de propósito | Igual ao `LdapAuthenticationService` |
| `app/config/translations.json` | Portado | `app/config/translations.json` |
| `app/database/*.db` | Portado | criados por `python -m app.database` |
| `app/database/*.sql` | Portado | `app/database/migracoes/` |
| `app/images/icon.png` | Portado | `public/icone-180.png` |
| `app/images/photos/` | Portado | `app/service/system/SystemPhotoService.py:` fora da pasta pública, com a permissão conferida |
| `app/images/stub.png` | Portado | `public/stub.png` |
| `app/lib/include/` | Portado | `lib/nucleo-react/engine/` |
