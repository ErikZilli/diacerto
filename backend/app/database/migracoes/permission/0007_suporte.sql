-- A tela de chamados voltou: a 0004 tinha tirado. Recebe quem já abre o próprio perfil.
-- Em um banco novo não há programa nenhum ainda: quem grava é app/database/dados_iniciais.py.

INSERT INTO system_program (id, name, controller)
SELECT (SELECT max(id) + 1 FROM system_program), 'Suporte', 'SystemSupportForm'
WHERE EXISTS (SELECT 1 FROM system_program)
    AND NOT EXISTS (SELECT 1 FROM system_program WHERE controller = 'SystemSupportForm');

INSERT INTO system_group_program (id, system_group_id, system_program_id)
SELECT (SELECT max(id) FROM system_group_program) + ROW_NUMBER() OVER (ORDER BY acesso.system_group_id),
    acesso.system_group_id, suporte.id
FROM system_group_program acesso
JOIN system_program perfil ON perfil.id = acesso.system_program_id AND perfil.controller = 'SystemProfileView'
JOIN system_program suporte ON suporte.controller = 'SystemSupportForm'
WHERE NOT EXISTS (SELECT 1 FROM system_group_program WHERE system_program_id = suporte.id);
