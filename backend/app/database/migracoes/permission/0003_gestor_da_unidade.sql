-- De quais unidades a pessoa é gestora. Quem já era gestor continua só na unidade principal.

ALTER TABLE system_user_unit ADD COLUMN manager char(1);

UPDATE system_user_unit SET manager = 'Y'
WHERE system_unit_id = (SELECT u.system_unit_id FROM system_users u WHERE u.id = system_user_unit.system_user_id)
AND system_user_id IN (
    SELECT up.system_user_id FROM system_user_program up
    JOIN system_program p ON p.id = up.system_program_id WHERE p.controller = 'SystemUnitUserForm');
