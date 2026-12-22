-- Tira os programas que não têm tela. A lista é a mesma de DESATIVADOS em app/database/dados_iniciais.py.

UPDATE system_users SET frontpage_id = NULL WHERE frontpage_id IN (
    SELECT id FROM system_program WHERE controller IN (
        'SystemDatabaseExplorer', 'SystemTableList', 'SystemSQLPanel', 'SystemModulesCheckView',
        'SystemPHPInfoView', 'WelcomeDashboardView', 'SystemSupportForm'));

DELETE FROM system_group_program WHERE system_program_id IN (
    SELECT id FROM system_program WHERE controller IN (
        'SystemDatabaseExplorer', 'SystemTableList', 'SystemSQLPanel', 'SystemModulesCheckView',
        'SystemPHPInfoView', 'WelcomeDashboardView', 'SystemSupportForm'));

DELETE FROM system_user_program WHERE system_program_id IN (
    SELECT id FROM system_program WHERE controller IN (
        'SystemDatabaseExplorer', 'SystemTableList', 'SystemSQLPanel', 'SystemModulesCheckView',
        'SystemPHPInfoView', 'WelcomeDashboardView', 'SystemSupportForm'));

DELETE FROM system_program_method_role WHERE system_program_id IN (
    SELECT id FROM system_program WHERE controller IN (
        'SystemDatabaseExplorer', 'SystemTableList', 'SystemSQLPanel', 'SystemModulesCheckView',
        'SystemPHPInfoView', 'WelcomeDashboardView', 'SystemSupportForm'));

DELETE FROM system_program WHERE controller IN (
    'SystemDatabaseExplorer', 'SystemTableList', 'SystemSQLPanel', 'SystemModulesCheckView',
    'SystemPHPInfoView', 'WelcomeDashboardView', 'SystemSupportForm');

UPDATE system_program SET name = 'Informações do servidor'
WHERE controller = 'SystemInformationView' AND name = 'Informações do sistema';
