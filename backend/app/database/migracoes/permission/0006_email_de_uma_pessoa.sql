-- Um e-mail é de uma pessoa só, com maiúscula ou não. A tela já conferia, mas dois cadastros ao mesmo tempo passavam.
-- Repetido em um banco antigo: fica com quem está ativo e tem o menor código. Os outros ficam sem e-mail, e
-- `python -m app.database` mostra quem são.

UPDATE system_users SET email = NULL WHERE trim(email) = '';

UPDATE system_users SET email = trim(email) WHERE email <> trim(email);

UPDATE system_users SET email = NULL WHERE EXISTS (
    SELECT 1 FROM system_users dono WHERE upper(dono.email) = upper(system_users.email)
    AND (CASE WHEN dono.active = 'Y' THEN 0 ELSE 1 END < CASE WHEN system_users.active = 'Y' THEN 0 ELSE 1 END
        OR (CASE WHEN dono.active = 'Y' THEN 0 ELSE 1 END = CASE WHEN system_users.active = 'Y' THEN 0 ELSE 1 END
            AND dono.id < system_users.id)));

CREATE UNIQUE INDEX sys_users_email_idx ON system_users (upper(email));
