# ADR 0003: tempo injetado e relógio simulado por empresa

- Status: aceita
- Data: 2026-12-22

## Contexto
As regras do Pix dependem de hora e data (10 a 2 dias antes, 0h às 8h, 18h às 21h, 3 datas em 7 dias, 22h e 23h59 da véspera). Testar e demonstrar isso esperando o tempo real é impossível.

## Decisão
Nenhuma regra lê a hora do sistema. Todas recebem um `Relogio`. Tarefas futuras ficam na tabela `tarefa_agendada`. O Celery Beat roda as vencidas pela hora real; o simulador roda as vencidas pelo relógio da empresa ao "avançar".

## Consequências
- O mesmo código roda na demo e em produção.
- Testes determinísticos, sem `sleep` e sem mock de data global.
- Ideia parecida com os test clocks da Stripe, aplicada às regras do Bacen.
