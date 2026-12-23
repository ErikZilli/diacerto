-- O texto fica uma vez por envio, e a mensagem de cada pessoa aponta para ele por sending_id.

CREATE TABLE system_message_text (
    id integer PRIMARY KEY,
    message text
);
UPDATE system_message SET sending_id = id WHERE sending_id IS NULL;
INSERT INTO system_message_text (id, message)
    SELECT sending_id, message FROM system_message
    WHERE id IN (SELECT MIN(id) FROM system_message GROUP BY sending_id);
ALTER TABLE system_message DROP COLUMN message;
