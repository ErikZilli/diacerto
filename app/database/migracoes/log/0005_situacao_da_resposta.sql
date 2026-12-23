-- O código HTTP da resposta: separa o pedido atendido do recusado.

ALTER TABLE system_request_log ADD COLUMN response_status integer;
