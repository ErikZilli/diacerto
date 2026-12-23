-- O código da primeira cópia de cada envio, igual em todas: diz quem mais recebeu a mesma mensagem, para poder
-- responder a todos. As mensagens antigas ficam sem ele, e a resposta vai só para quem mandou.

ALTER TABLE system_message ADD COLUMN sending_id integer;
CREATE INDEX system_message_envio ON system_message (sending_id);
