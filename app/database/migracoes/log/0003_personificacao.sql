-- Quem estava usando a conta de outra pessoa quando a linha foi gravada.

ALTER TABLE system_change_log ADD COLUMN impersonated_by varchar(256);
ALTER TABLE system_sql_log ADD COLUMN impersonated_by varchar(256);
ALTER TABLE system_request_log ADD COLUMN impersonated_by varchar(256);
ALTER TABLE system_auth_log ADD COLUMN impersonated_by varchar(256);
