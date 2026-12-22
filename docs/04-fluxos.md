# 04 · Fluxos e estados

## Ciclo de vida da assinatura

```mermaid
stateDiagram-v2
    [*] --> EmTeste: assina plano com teste grátis
    [*] --> Ativa: assina e paga o 1º ciclo (jornada 3)
    EmTeste --> Ativa: teste acaba e a 1ª cobrança é paga
    EmTeste --> Cancelada: cancela durante o teste
    Ativa --> EmAtraso: cobrança do ciclo falha
    EmAtraso --> Ativa: nova tentativa ou 2ª via paga
    EmAtraso --> Suspensa: régua esgota os passos
    Suspensa --> Ativa: paga a fatura em aberto
    Ativa --> NaoVaiRenovar: pede cancelamento no fim do ciclo
    NaoVaiRenovar --> Ativa: desiste de cancelar
    NaoVaiRenovar --> Cancelada: ciclo termina
    Ativa --> Cancelada: cancela agora (ou arrependimento em 7 dias)
    Suspensa --> Cancelada: régua cancela
    Cancelada --> [*]
```

## Autorização do Pix Automático (jornada 2, com teste grátis)

```mermaid
sequenceDiagram
    actor A as Assinante
    participant P as Portal Diacerto
    participant API as API Diacerto
    participant SIM as Simulador (banco do pagador)
    A->>P: escolhe plano com 7 dias grátis
    P->>API: POST /assinaturas
    API->>API: cria assinatura EmTeste
    API->>SIM: cria recorrência (valor variável, PERMITE_3R_7D)
    SIM-->>API: QR Code da recorrência (status CRIADA)
    API-->>P: mostra QR
    A->>SIM: autoriza no "app do banco" (define teto opcional)
    SIM-->>API: webhook recorrência APROVADA
    API->>API: evento autorizacao_aprovada
    API-->>A: aviso de fim de teste 3 dias antes (RF22)
```

## Ciclo de cobrança de um mês

```mermaid
sequenceDiagram
    participant R as Relógio / Celery Beat
    participant API as Motor de cobrança
    participant SIM as Simulador (banco do pagador)
    participant RG as Régua
    R->>API: D-10 a D-2: gerar fatura do ciclo
    API->>SIM: envia cobrança (txid, valor)
    SIM-->>API: aceita (ATIVA) ou rejeita (teto, autorização cancelada)
    R->>SIM: dia D, 0h às 8h: liquidação
    alt tem saldo
        SIM-->>API: tentativa PAGA, cobrança CONCLUIDA
        API->>API: fatura paga, assinatura Ativa
    else sem saldo
        SIM-->>API: tentativa REJEITADA (saldo)
        R->>SIM: mesmo dia, 18h às 21h: nova tentativa obrigatória
        alt pagou à noite
            SIM-->>API: PAGA
        else falhou de novo
            SIM-->>API: REJEITADA
            API->>API: assinatura EmAtraso
            API->>RG: falha registrada
            RG->>API: agenda NTAG para D+2 (até 3 datas em 7 dias, mesmo valor)
            RG->>API: esgotou: suspende assinatura (autorização segue ativa)
        end
    end
```

## Relógio simulado

```mermaid
sequenceDiagram
    actor V as Visitante
    participant T as Tela do simulador
    participant API as API Diacerto
    participant F as Fila de tarefas
    V->>T: clica "avançar 1 dia"
    T->>API: POST /simulador/avancar {horas: 24}
    loop cada tarefa vencida entre agora e agora+24h, em ordem
        API->>F: executa (gerar fatura, liquidar, tentar, régua, aviso)
        F-->>API: eventos gerados
    end
    API->>API: relógio.agora += 24h
    API-->>T: lista de eventos por assinatura
    T-->>V: linha do tempo animada
```

## Troca de plano no meio do ciclo (RN13)

1. Assinante escolhe o plano novo no portal.
2. API calcula por dia: crédito = preço antigo x dias restantes / dias do ciclo; débito = preço novo x dias restantes / dias do ciclo.
3. Tela mostra a prévia (ex.: "crédito de R$ 33,00, débito de R$ 66,00, você paga R$ 33,00 agora").
4. Confirmou: cobrança avulsa da diferença (ou crédito na próxima fatura) e a recorrência de valor variável segue sem nova autorização.
5. Se o novo valor passar do teto do pagador, a cobrança é rejeitada e a tela pede para aumentar o limite no banco ou pagar avulso.
