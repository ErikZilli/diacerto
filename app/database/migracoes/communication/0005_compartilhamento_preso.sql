-- As unidades de quem compartilhou, separadas por vírgula, quando o dono foi excluído e outra pessoa herdou o
-- documento ou a pasta. Preenchida, só essas unidades abrem. Vazia, vale a regra de sempre: dono e leitor
-- dividem uma unidade.

ALTER TABLE system_document_group ADD COLUMN system_unit_ids text;
ALTER TABLE system_document_user ADD COLUMN system_unit_ids text;
ALTER TABLE system_folder_group ADD COLUMN system_unit_ids text;
ALTER TABLE system_folder_user ADD COLUMN system_unit_ids text;
