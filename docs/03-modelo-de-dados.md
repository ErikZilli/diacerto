# 03 · Modelo de dados (PostgreSQL)

Convenções: chave primária `id` (UUID), `empresa_id` em toda tabela de negócio (isolamento, RF04), dinheiro em centavos (`*_centavos BIGINT`), datas em `TIMESTAMPTZ` (UTC). Status do Pix copiados da API do Bacen. Migrações com Alembic.

## Diagrama entidade-relacionamento

```mermaid
erDiagram
    EMPRESA ||--o{ MEMBRO : tem
    USUARIO ||--o{ MEMBRO : participa
    PAPEL ||--o{ MEMBRO : define
    PAPEL ||--o{ PERMISSAO : concede
    EMPRESA ||--|| RELOGIO : usa
    EMPRESA ||--o{ PLANO : oferece
    EMPRESA ||--o{ ASSINANTE : atende
    EMPRESA ||--o{ REGUA : configura
    REGUA ||--o{ REGUA_PASSO : tem
    ASSINANTE ||--o{ ASSINATURA : contrata
    PLANO ||--o{ ASSINATURA : base
    ASSINATURA ||--o{ RECORRENCIA_PIX : autoriza
    ASSINATURA ||--o{ FATURA : gera
    FATURA ||--o| COBRANCA_PIX : cobrada_por
    RECORRENCIA_PIX ||--o{ COBRANCA_PIX : agenda
    COBRANCA_PIX ||--o{ TENTATIVA : tem
    ASSINATURA ||--o{ EVENTO : registra
    EMPRESA ||--o{ AUDITORIA : guarda

    EMPRESA {
        uuid id PK
        text nome
        text cnpj
        text fuso
        bool demo
    }
    USUARIO {
        uuid id PK
        text nome
        text email UK
        text senha_hash
    }
    MEMBRO {
        uuid empresa_id FK
        uuid usuario_id FK
        uuid papel_id FK
    }
    PAPEL {
        uuid id PK
        uuid empresa_id FK
        text nome
    }
    PERMISSAO {
        uuid papel_id FK
        text tela
        text acao
    }
    RELOGIO {
        uuid empresa_id PK
        timestamptz agora
    }
    PLANO {
        uuid id PK
        uuid empresa_id FK
        text nome
        bigint preco_centavos
        text periodicidade
        int dias_teste
        bool ativo
    }
    ASSINANTE {
        uuid id PK
        uuid empresa_id FK
        text nome
        text email
        text cpf_ficticio
    }
    ASSINATURA {
        uuid id PK
        uuid empresa_id FK
        uuid assinante_id FK
        uuid plano_id FK
        text status
        date inicio
        date fim_teste
        date ciclo_inicio
        date ciclo_fim
        bool cancelar_no_fim
    }
    RECORRENCIA_PIX {
        uuid id PK
        uuid assinatura_id FK
        text id_rec
        text jornada
        text status
        text politica_retentativa
        bigint piso_centavos
        bigint teto_pagador_centavos
    }
    FATURA {
        uuid id PK
        uuid empresa_id FK
        uuid assinatura_id FK
        date vencimento
        bigint valor_centavos
        text status
        text meio
    }
    COBRANCA_PIX {
        uuid id PK
        uuid fatura_id FK
        uuid recorrencia_id FK
        text txid
        text status
        timestamptz enviada_em
    }
    TENTATIVA {
        uuid id PK
        uuid cobranca_id FK
        text tipo
        date data
        text status
        text motivo
    }
    REGUA {
        uuid id PK
        uuid empresa_id FK
        text meio
    }
    REGUA_PASSO {
        uuid id PK
        uuid regua_id FK
        int dia
        text acao
        text mensagem
    }
    EVENTO {
        uuid id PK
        uuid assinatura_id FK
        timestamptz quando
        text tipo
        jsonb dados
    }
    AUDITORIA {
        uuid id PK
        uuid empresa_id FK
        uuid usuario_id FK
        timestamptz quando
        text acao
        jsonb antes
        jsonb depois
    }
```

## Notas
- `teto_pagador_centavos` existe só no simulador (é o "banco do pagador"). A API da empresa nunca devolve esse campo (RN03).
- `RECORRENCIA_PIX.status`: `CRIADA`, `APROVADA`, `REJEITADA`, `EXPIRADA`, `CANCELADA`.
- `COBRANCA_PIX.status`: `CRIADA`, `ATIVA`, `CONCLUIDA`, `EXPIRADA`, `REJEITADA`, `CANCELADA`.
- `TENTATIVA.tipo`: `AGND` (normal), `NTAG` (nova tentativa em outro dia), `RIFL` (reenvio por erro). `TENTATIVA.status`: `SOLICITADA`, `AGENDADA`, `PAGA`, `CANCELADA`, `REJEITADA`, `EXPIRADA`.
- Restrição única parcial: uma tentativa em aberto por cobrança (`UNIQUE (cobranca_id) WHERE status IN ('SOLICITADA','AGENDADA')`, RN08).
- Restrição única: uma fatura por assinatura por ciclo (RN01).
- Índices para o painel: `fatura (empresa_id, status, vencimento)`, `assinatura (empresa_id, status)`, `evento (assinatura_id, quando)`.
- `EVENTO` é a linha do tempo da assinatura e a fonte do movimento do MRR.
- `tarefa_agendada (id, empresa_id, executar_em, tipo, dados jsonb, status, chave_idempotencia)`: fila das ações futuras (gerar fatura, liquidar, nova tentativa, passo da régua, aviso). Ver ADR 0003. Índice `(status, executar_em)`.
