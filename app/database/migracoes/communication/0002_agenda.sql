-- Minuto da última execução: dois agendadores no mesmo minuto não repetem a tarefa.

ALTER TABLE system_schedule ADD COLUMN last_run varchar(16);
