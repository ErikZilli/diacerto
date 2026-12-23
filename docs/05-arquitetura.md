# 05 · Arquitetura

## Contexto

```mermaid
flowchart LR
    dona([Dona e operador da empresa]) --> painel[Painel web Diacerto]
    assinante([Assinante]) --> portal[Portal do assinante]
    visitante([Visitante da demo]) --> painel
    painel --> api[(API Diacerto)]
    portal --> api
    api --> sim[Simulador do banco do pagador<br/>Pix Automático, boleto, cartão]
    api --> email[E-mail simulado<br/>caixa de saída na tela]
```

## Containers

```mermaid
flowchart TB
    subgraph Navegador
        web[React + TypeScript + Vite<br/>painel, portal e simulador]
    end
    subgraph Servidor
        api[FastAPI async<br/>rotas, serviços, repositórios]
        worker[Celery worker<br/>motor de cobrança, régua, avisos]
        beat[Celery Beat<br/>a cada minuto: rodar tarefas vencidas]
        simu[Módulo simulador<br/>regras do Bacen, sem rede]
    end
    db[(PostgreSQL<br/>dados + fila de tarefas agendadas)]
    redis[(Redis<br/>broker e cache)]
    web -->|HTTPS JSON + cookie HttpOnly| api
    api --> db
    api --> redis
    worker --> db
    beat --> redis
    redis --> worker
    api --> simu
    worker --> simu
```

## Base: starter FastAPI do João Flávio
O backend parte do [fastapi-async-sqlmodel-starter](https://github.com/joaoflaviosantos/fastapi-async-sqlmodel-starter) (MIT), que já traz FastAPI async, SQLModel, Alembic, PostgreSQL, Redis, Celery com Beat, JWT com refresh em cookie HttpOnly, revogação de token e testes contra Postgres real.

| Do starter | O que muda no Diacerto |
|---|---|
| Arquitetura rotas, serviços e repositórios | Mantida |
| Login, usuários, revogação de token | Mantidos, com troca das senhas padrão |
| Exemplo de blog (posts e tags) | Removido |
| "Tiers" com limite de requisições | Viram limite por plano da própria empresa no Diacerto (opcional) |
| Dono checado à mão em cada serviço | Substituído por isolamento por `empresa_id` no repositório base (RF04) |
| Celery Beat | Mantido, rodando o motor de tarefas agendadas |

## Decisão central: tempo como dependência
Nenhum código de regra chama `datetime.now()`. Toda regra recebe o "agora" de um `Relogio`:
- **Produção:** `RelogioReal` (hora do servidor).
- **Demo e testes:** `RelogioSimulado`, guardado por empresa na tabela `relogio`.

As tarefas futuras (gerar fatura, liquidar, nova tentativa, passo da régua, aviso de teste) são linhas numa tabela `tarefa_agendada (empresa_id, executar_em, tipo, dados, status)`. O Beat, a cada minuto, roda as vencidas pelo relógio real. O botão "avançar 1 dia" roda as vencidas pelo relógio simulado da empresa, em ordem. É o mesmo código nos dois casos, por isso a demo prova o comportamento de produção.

## Pastas (planejadas)
```
app/       módulos do Diacerto em control/, model/ e service/: empresas, planos, assinaturas, cobranca, simulador, regua, painel, portal
lib/       o framework: nucleo (Python) e nucleo-react (React)
docs/      este material + adr/
design/    mockup e prints
```

## Segurança
- Isolamento por empresa testado: um teste por recurso tenta ler dado de outra empresa e espera 404.
- Cookie HttpOnly + Secure + SameSite, CORS restrito à origem do front.
- Idempotência por chave em toda operação de cobrança.
- Sem senha padrão, sem segredo no repositório (`.env.example` só com nomes).
