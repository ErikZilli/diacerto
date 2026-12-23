# ADR 0001: usar o fastapi-async-sqlmodel-starter como base do backend

- Status: aceita
- Data: 2026-12-22
- Nota (2026-12-23): escrita quando o molde e o Diacerto, o primeiro sistema feito com ele, eram um repositório só. A camada de dados e de páginas é a do ADR 0005.

## Contexto
O Diacerto precisa de API async, PostgreSQL com migrações, tarefas agendadas e login seguro. Escrever isso do zero gasta dias e não é o diferencial do projeto.

## Opções
1. Do zero com FastAPI.
2. Starter fastapi-async-sqlmodel-starter (MIT, ativo em 2026-12).
3. Django + DRF.

## Decisão
Opção 2. Já traz SQLModel, Alembic, Celery Beat, JWT com refresh em cookie e testes contra Postgres real. O tempo vai para cobrança, simulador e régua.

## Consequências
- Crédito ao autor no README.
- Trocar senhas e valores padrão antes de qualquer publicação.
- Isolamento multiempresa precisa ser adicionado (o starter checa dono à mão).
