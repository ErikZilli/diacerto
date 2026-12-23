-- Quem abriu o chamado de suporte, para limitar quantos cada pessoa abre por hora. Nos outros e-mails fica vazio.

ALTER TABLE system_mail_outbox ADD COLUMN system_user_id integer;
CREATE INDEX system_mail_outbox_pessoa ON system_mail_outbox (system_user_id, created_at);
