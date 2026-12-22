# 01 · Visão do produto (Diacerto)

> Plataforma de assinaturas multiempresa com simulador das regras do Pix Automático. Projeto de portfólio: gateway simulado, nenhum dinheiro real, dados fictícios, sem vínculo com o Banco Central.

## Problema
Pequenas empresas brasileiras que vendem por assinatura (academia, curso online, clube, SaaS) cobram todo mês "na mão": mandam Pix, conferem extrato, correm atrás de quem atrasou. As ferramentas abertas de assinatura são gringas, feitas em volta do cartão e da Stripe, e não falam Pix Automático nem boleto.

## Proposta
Um sistema em que a empresa cria planos, o assinante autoriza o Pix Automático uma vez e, a partir daí, o Diacerto agenda, cobra, tenta de novo, avisa e suspende sozinho, seguindo as regras do Bacen. Um relógio simulado ("avançar 1 dia") mostra todo esse ciclo acontecendo na frente de quem visita a demo.

## Pessoas
| Pessoa | Quem é | O que quer |
|---|---|---|
| Dona da empresa | Administra o negócio | Saber quanto entra por mês, quem está devendo e o que fazer hoje |
| Operador | Funcionário da empresa | Cadastrar plano, ver assinante, reenviar cobrança |
| Assinante | Cliente final | Pagar sem pensar, ver faturas, trocar de plano e cancelar fácil |
| Visitante da demo | Recrutador, dev | Entender o projeto em 2 minutos |

## Escopo da v1 (ordem de entrega)
1. **Base:** empresas (multi-tenant), usuários e permissão por tela, planos, assinantes, assinaturas, relógio simulado.
2. **Cobrança:** Pix Automático simulado (jornadas 2 e 3, valor variável), agendamento de 10 a 2 dias antes, débito 0h às 8h, nova tentativa 18h às 21h, até 3 datas em 7 dias com o mesmo valor, cancelamentos com os prazos do Bacen.
3. **Régua e painel:** régua de cobrança por meio de pagamento, painel com MRR, movimento do MRR, churn, inadimplência e previsão; lista "precisa de atenção hoje".
4. **Portal do assinante:** faturas, troca de plano com prévia do proporcional, cancelar em 2 cliques, arrependimento de 7 dias, aviso de fim de teste 3 dias antes.
5. **Depois:** boleto simulado com multa e juros, cartão simulado, cupom, NFS-e simulada.

## Fora do escopo
- Integração com banco ou gateway real.
- Emissão de nota com valor fiscal.
- Pausa de assinatura via Pix Automático (o Bacen não prevê).

## Como saber que deu certo
- Visitante entra na demo e vê um ciclo completo (agendar, falhar, tentar de novo, pagar ou suspender) em menos de 2 minutos.
- Cada regra do Bacen tem um teste automatizado que cita a fonte (guia, FAQ ou API).
- Os números do painel batem com a definição da seção "Métricas" de `02-requisitos.md`.
