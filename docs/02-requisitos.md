# 02 · Requisitos e regras de negócio

Fontes das regras do Pix: GUIA (Guia de implementação do Pix Automático v1.3), FAQ (FAQ para participantes) e API (API Pix 2.11.0). Detalhes em `pesquisa.md`.

## Requisitos funcionais

### Empresas e acesso
- **RF01** Cadastrar empresa (nome, CNPJ fictício, fuso, alíquota de ISS simulada).
- **RF02** Usuário pertence a uma ou mais empresas, com papel por empresa (dona, operador, leitura).
- **RF03** Permissão por tela e por ação (ver, criar, editar, cancelar), no modelo de grupos e programas.
- **RF04** Todo dado de negócio fica isolado por empresa: um usuário nunca lê dado de outra empresa.
- **RF05** Registro de auditoria de toda ação que muda dinheiro (quem, quando, antes e depois).

### Planos e assinaturas
- **RF06** Plano com nome, preço, periodicidade (semanal, mensal, trimestral, semestral, anual) e dias de teste grátis.
- **RF07** Assinante com nome, e-mail, CPF fictício e meio de pagamento preferido.
- **RF08** Assinatura liga assinante a plano, com status: em teste, ativa, em atraso, não vai renovar, suspensa, cancelada.
- **RF09** Troca de plano mostra a prévia do proporcional (crédito e débito) antes de confirmar.
- **RF10** Cancelamento: imediato ou no fim do ciclo, à escolha do assinante.

### Pix Automático simulado
- **RF11** Autorização pelas jornadas 2 (QR só da recorrência, para teste grátis) e 3 (QR com 1º pagamento).
- **RF12** Recorrência sempre de valor variável, com piso opcional da empresa.
- **RF13** Agendar cada cobrança entre 10 e 2 dias corridos antes do vencimento.
- **RF14** Simular a resposta do banco do pagador (aceita, rejeita por teto, rejeita por autorização cancelada).
- **RF15** Liquidação simulada na janela das 0h às 8h e nova tentativa obrigatória das 18h às 21h do mesmo dia.
- **RF16** Novas tentativas em outros dias pela régua, respeitando as regras RN05 a RN08.
- **RF17** Cancelamento de cobrança, de autorização e de recorrência com os prazos da RN09.

### Régua, painel e portal
- **RF18** Régua de cobrança configurável por empresa e por meio de pagamento (passos com dia, ação e mensagem).
- **RF19** Painel: MRR, movimento do MRR (novo, expansão, reativação, redução, cancelado), churn de clientes, inadimplência, recuperado pela régua e previsão do mês.
- **RF20** Lista "precisa de atenção hoje" (cobrança rejeitada, teto estourado, teste acabando).
- **RF21** Portal do assinante: faturas, segunda via, trocar meio de pagamento, trocar plano, cancelar em 2 cliques.
- **RF22** Aviso de fim de teste grátis 3 dias antes, com data, valor e link para cancelar.

### Relógio simulado
- **RF23** Cada empresa da demo tem um relógio próprio. "Avançar 1 hora", "avançar 1 dia" e "ir para data" rodam todas as tarefas que venceram no caminho, em ordem.
- **RF24** Tela do simulador mostra, a cada avanço, o que aconteceu em cada assinatura.
- **RF25** "Reiniciar demo" volta a empresa de demonstração ao estado inicial.

### Depois da v1
- **RF26** Boleto simulado com multa e juros. **RF27** Cartão simulado. **RF28** Cupom. **RF29** NFS-e simulada.

## Regras de negócio
- **RN01** Uma cobrança por ciclo por recorrência (API).
- **RN02** Data de vencimento em dia não útil vai para o próximo dia útil, salvo se a empresa desligar (GUIA 4).
- **RN03** Cobrança acima do teto do pagador é rejeitada. A empresa só vê a rejeição, nunca o teto (GUIA 2.2.2).
- **RN04** Sem saldo na janela das 0h às 8h: nova tentativa obrigatória das 18h às 21h do mesmo dia (GUIA 5.1).
- **RN05** Nova tentativa em outro dia só se a recorrência for `PERMITE_3R_7D` (GUIA 5.1).
- **RN06** No máximo 3 datas diferentes, até 7 dias corridos depois da data original, sem invadir o ciclo seguinte (GUIA 5.1).
- **RN07** A nova tentativa tem o mesmo valor da cobrança original: sem multa e sem juros (GUIA 5.1, FAQ 7.8).
- **RN08** Só uma tentativa em aberto por vez. O pedido sai até 23h59 do dia anterior (API, GUIA 5.1).
- **RN09** Cancelar cobrança: pagador até 23h59 da véspera, recebedor até 22h da véspera. Cancelar recorrência pelo recebedor derruba D+1 em diante, ou D+2 se depois das 22h (GUIA 3.7, 4.1).
- **RN10** Esgotadas as tentativas, a autorização continua ativa para o próximo ciclo (FAQ 5.3). Quem suspende a assinatura é a régua, não o Pix.
- **RN11** Arrependimento: até 7 dias da contratação, cancelar devolve tudo o que foi pago (CDC, art. 49).
- **RN12** Atraso em boleto ou Pix avulso: multa de 2% + juros de 1% ao mês, proporcionais por dia (`valor + 2% + 1%/30 x dias`). Nunca no Pix Automático.
- **RN13** Proporcional da troca de plano: crédito do tempo não usado no plano antigo, débito do tempo restante no novo, calculado por dia.

## Requisitos não funcionais
- **RNF01** Valores em centavos (inteiro) no banco e no código. Nada de ponto flutuante para dinheiro.
- **RNF02** Toda operação de cobrança é idempotente (chave de idempotência por evento).
- **RNF03** Datas guardadas em UTC; regras de janela avaliadas no fuso da empresa (padrão America/Sao_Paulo).
- **RNF04** Cada regra RN01 a RN13 tem pelo menos um teste automatizado que cita a fonte no nome ou na docstring.
- **RNF05** Demo pública roda sem chave, sem custo e sem dado real.
- **RNF06** Senhas com hash forte; nenhuma senha padrão do starter no repositório.

## Métricas (definições)
- **MRR:** soma do valor mensal das assinaturas ativas e em atraso, sem imposto e sem quem está em teste. Plano anual entra dividido por 12.
- **Churn de clientes:** cancelados em 30 dias / (ativos há 30 dias + novos no período).
- **Recuperado pela régua:** valor de cobranças que falharam e depois foram pagas.
