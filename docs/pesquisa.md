# Pesquisa: plataforma de assinaturas brasileira (open source)

Data: 2026-12-22. Buscas feitas na API do GitHub, documentos oficiais do Banco Central baixados e lidos, textos de lei no Planalto, API da Câmara e telas abertas de verdade. Estrelas e situação dos repositórios são desse dia.

## Resumo

1. **"Sistema de assinaturas" sozinho é clichê. A versão brasileira completa é rara.** Não achei nenhum projeto aberto que junte várias empresas, Pix Automático, boleto, régua, troca proporcional e painel de MRR.
2. **O diferencial não é ter Pix Automático, é simular as regras certas do Bacen.** Pelo menos três projetos abertos já tratam de Pix Automático, um deles também em Python.
3. **Duas regras do Pix mudam o desenho do sistema:** a nova tentativa tem que ter o mesmo valor (não cabe multa nem juros) e uma autorização de valor fixo não aceita mudança de preço (trocar de plano exige nova autorização).
4. **Gancho atual:** em 08/12/2026 a Câmara aprovou o PL 4.734/2024, sobre cancelar assinatura e avisar fim de teste grátis. Está no Senado, ainda não é lei.
5. **Veredito: vale fazer**, desde que o simulador do Pix Automático seja o centro do projeto, e não um detalhe.

---

## 1. Originalidade

### Tamanho do campo (resultados brutos da busca do GitHub)

| Busca | Repositórios |
|---|---|
| `subscription billing` | 4.669 |
| `recurring billing` | 1.480 |
| `subscription billing` só em Python | 641 |
| `mrr churn dashboard` | 223 |
| `subscription billing fastapi` | 122 |
| `pix automatico` | 113 |
| `cobrança recorrente` | 68 |
| `dunning proration` | 37 |
| `pix recorrente` | 25 |
| `boleto recorrente` | 9 |

Os números têm ruído. Em "pix automatico" aparecem bots de Telegram, rifas e páginas de golpe que usam a expressão como "Pix que cai sozinho", não o produto do Bacen.

### Os grandes (nenhum com foco no Brasil)

| Projeto | Estrelas | Linguagem | Brasil? |
|---|---|---|---|
| [Lago](https://github.com/getlago/lago) | 11.023 | Go / Ruby | `boleto` aparece em 4 arquivos do código, ligados à Stripe. `pix`: 0 |
| [Polar](https://github.com/polarsource/polar) | 10.578 | Python | `boleto`: 0 |
| [Flexprice](https://github.com/flexprice/flexprice) | 6.866 | Go | Só falsos positivos de `pix` (ex.: "pixel") nos arquivos listados |
| [Kill Bill](https://github.com/killbill/killbill) | 5.913 | Java | `boleto`: 0, `pix`: 0 |
| [Meteroid](https://github.com/meteroid-oss/meteroid) | 1.394 | Rust | `boleto`: 0 |
| [BillaBear](https://github.com/billabear/billabear) | 761 | PHP | README não cita Pix nem boleto |

Limite: a busca de código do GitHub cobre só o repositório principal. Pode existir plugin de terceiro.

### Os brasileiros mais próximos

| Projeto | O que é | O que falta perto da nossa ideia |
|---|---|---|
| [cobranca-api](https://github.com/Maxwbh/cobranca-api) (8 estrelas, Python) | API de cobrança: boleto, CNAB, Pix e Pix Automático em bancos reais | É a camada de pagamento. O README não apresenta gestão de planos, MRR ou churn |
| [pix-automatico-reference](https://github.com/Paulo-Marcos-Lucio/pix-automatico-reference) (4 estrelas, Java + React) | Referência técnica de Pix Automático com painel operacional | **Concorrente mais forte.** O README lista consentimento, assinatura e cobrança, sem cupom, boleto, troca proporcional ou MRR |
| [vintem](https://github.com/vintemhq/vintem) (1 estrela, Go) | Gateway Pix próprio, com sandbox e Pix Automático | Só o gateway |
| [pix-automatico-pronto](https://github.com/ManoelVictorD/pix-automatico-pronto) (0 estrelas, JavaScript) | Agenda de cobranças Pix Automático; já traz a janela de 2 a 10 dias e o prazo das 23h59 | Roda só no aparelho: dados locais, sem várias empresas |
| [saas-assinatura / Orçaí](https://github.com/mindoramapp/saas-assinatura) (1 estrela, TypeScript) | Portfólio: SaaS com papéis, Stripe e métricas | Assinatura é meio, não produto. README não cita Pix nem boleto |
| [datash](https://github.com/luanca3213/datash-cobranca-automatica) (1 estrela) | Vitrine de sistema de cobrança por Pix e WhatsApp | O próprio README se define como apresentação do projeto |
| [freelancer_billing](https://github.com/mailvolpe/freelancer_billing) (48 estrelas, PHP) | Cobrança recorrente simples | Sem atualização desde 2016 |

**Na mesma pilha (FastAPI + PostgreSQL)** já existem back-ends genéricos em inglês, como [este](https://github.com/Harika-2310/Subscription-Management-and-Automated-Billing-Platform) e [este](https://github.com/udhayasa0507-stackly/subledger-billing-system), com 1 estrela cada.

### Conclusão

- **Clichê:** CRUD de planos + Stripe + gráfico de MRR.
- **Raro:** a combinação brasileira completa. Não achei nenhum, o que não prova que não exista (repositório privado ou mal descrito não aparece).
- **Não prometer "o primeiro com Pix Automático".** Seria falso. Frase segura: "plataforma de assinaturas multiempresa com simulador das regras do Pix Automático".

---

## 2. Pix Automático de verdade

Fontes: [Guia de implementação v1.3](https://www.bcb.gov.br/content/estabilidadefinanceira/pix/automatico/guia_pix_automatico.pdf) (GUIA), [FAQ para participantes](https://www.bcb.gov.br/content/estabilidadefinanceira/pix/pix-automatico-FAQ-participantes.pdf) (FAQ) e [API Pix 2.11.0](https://github.com/bacen/pix-api/blob/master/openapi.yaml) (API), publicada em 18/12/2026.

Vocabulário: **recebedor** é a empresa que cobra, **pagador** é o assinante e **PSP** é o banco de cada um.

### Quatro jornadas de autorização (GUIA, seções 3.2 a 3.5)

| Jornada | Como é | Uso no projeto |
|---|---|---|
| 1 | Sem QR Code. O pedido chega no app do banco do pagador | Converter quem já é assinante |
| 2 | QR Code só com os dados da recorrência, sem cobrança | Teste grátis: autoriza agora, paga depois |
| 3 | QR Code com pagamento imediato + autorização, inseparáveis. O 1º pagamento é um Pix normal | Contratação sem teste |
| 4 | Paga ou agenda uma cobrança e só depois recebe a oferta de autorizar (opcional) | Migrar quem paga boleto ou Pix avulso |

A coluna de uso é sugestão minha. Para a primeira versão, bastam a 2 e a 3.

### Agendamento e liquidação

1. A cobrança é enviada **entre 10 e 2 dias corridos antes** da data de liquidação (FAQ 4.2 a 4.4).
2. O banco do pagador responde em **até 2 horas** (FAQ 8.3).
3. Data em dia não útil: por padrão vai para o **próximo dia útil**, contando feriado local do pagador. O recebedor pode desligar isso (GUIA 4).
4. Janela principal: **0h às 8h** (GUIA 5).
5. Sem saldo ou sem limite: o pagador é avisado e há nova tentativa obrigatória **entre 18h e 21h do mesmo dia** (GUIA 5.1).
6. **Uma cobrança por ciclo.** Periodicidades: semanal, mensal, trimestral, semestral e anual (API).

### Novas tentativas em outros dias (GUIA 5.1)

- Só se a recorrência permitir: `politicaRetentativa` é `NAO_PERMITE` ou `PERMITE_3R_7D`.
- No máximo **3 datas diferentes em até 7 dias corridos** da data original, sem invadir o ciclo seguinte.
- **Mesmo valor da cobrança original.** Multa e juros não entram aqui; podem ir no ciclo seguinte (FAQ 7.8).
- Envio até **23h59 do dia anterior**.
- Quem comanda é o recebedor: `POST /cobr/{txid}/retentativa/{data}`. É aqui que a régua de cobrança se encaixa.
- Não pode haver outra tentativa em aberto (API).
- O pagador **não** pode cancelar uma nova tentativa isolada (GUIA 5.1). Pode cancelar a autorização inteira, o que derruba as tentativas futuras (GUIA 3.7.1).
- Esgotou tudo: a autorização **continua ativa** para o próximo ciclo (FAQ 5.3).

### Cancelamento

| O quê | Quem | Prazo e efeito |
|---|---|---|
| Uma cobrança agendada | Pagador | Até 23h59 do dia anterior |
| Uma cobrança agendada | Recebedor | Tem que chegar ao banco do pagador até 22h do dia anterior |
| A autorização inteira | Pagador | Imediato. Só o débito do próprio dia é mantido |
| A recorrência inteira | Recebedor | Derruba débitos de D+1 em diante. Se chegar depois das 22h, só de D+2 em diante |

Fontes: GUIA 3.7 e 4.1. Cancelar uma cobrança não cancela a autorização (FAQ 5.9). Não existe pausa temporária no Pix Automático (FAQ 6.12).

### Valor fixo ou variável: decisão de arquitetura

- **Valor fixo:** cobrança com valor diferente é rejeitada (GUIA 4). Mudar o valor exige cancelar, criar outra recorrência e o cliente autorizar de novo (GUIA 3.8.1).
- **Valor variável:** o pagador pode definir um teto. Acima do teto, não agenda. O recebedor pode definir um piso para esse teto (FAQ 7.3).
- A API não aceita `valorRec` (fixo) e `valorMinimoRecebedor` (piso) juntos.
- O teto do pagador **não é informado ao recebedor** (GUIA 2.2.2). O simulador deve devolver só a rejeição, sem mostrar o teto na tela da empresa.

**Recomendação:** usar valor variável, para aceitar troca de plano, cupom e proporcional. Se a cobrança passar do teto, a tela mostra "peça ao cliente para aumentar o limite" e oferece Pix avulso ou boleto.

### Status para copiar no banco de dados (API)

- **Recorrência:** `CRIADA`, `APROVADA`, `REJEITADA`, `EXPIRADA`, `CANCELADA`
- **Pedido de confirmação (jornada 1):** `CRIADA`, `ENVIADA`, `RECEBIDA`, `REJEITADA`, `ACEITA`, `EXPIRADA`, `CANCELADA`
- **Cobrança:** `CRIADA`, `ATIVA`, `CONCLUIDA`, `EXPIRADA`, `REJEITADA`, `CANCELADA`
- **Tentativa:** `SOLICITADA`, `AGENDADA`, `PAGA`, `CANCELADA`, `REJEITADA`, `EXPIRADA`
- **Tipo da tentativa:** `AGND` (normal), `NTAG` (nova tentativa em outro dia), `RIFL` (reenvio por erro)

---

## 3. Regras brasileiras que pesam

Resumo técnico para modelar o sistema, não parecer jurídico.

### Cancelamento e teste grátis

**Já vale:**
- **7 dias de arrependimento** em contratação fora do estabelecimento, com devolução de tudo que foi pago: [CDC, art. 49](https://www.planalto.gov.br/ccivil_03/leis/l8078compilado.htm).
- O arrependimento pode ser exercido **pela mesma ferramenta da contratação**, com confirmação imediata: [Decreto 7.962/2013, art. 5º](https://www.planalto.gov.br/ccivil_03/_ato2011-2014/2013/decreto/d7962.htm). O art. 4º exige atendimento eletrônico que resolva cancelamento, com resposta em até 5 dias.
- Cobrança indevida paga: devolução em dobro, salvo engano justificável (CDC, art. 42).

**Cuidado com um erro comum:** o [Decreto 11.034/2022](https://www.planalto.gov.br/ccivil_03/_ato2019-2022/2022/decreto/D11034.htm) (Lei do SAC) garante cancelar por todos os canais de contratação, mas o art. 1º limita a regra a **serviços regulados pelo Executivo federal**. Não vale automaticamente para qualquer SaaS.

**Vem aí (ainda não é lei):** [PL 4.734/2024](https://dadosabertos.camara.leg.br/api/v2/proposicoes/2476625), aprovado na Câmara em 08/12/2026 e remetido ao Senado em 15/12/2026. O [texto enviado](https://www.camara.leg.br/proposicoesWeb/prop_mostrarintegra?codteor=3213541) prevê:
- cancelamento imediato e simplificado, com suspensão das cobranças futuras;
- aviso **30 dias antes** de renovar contrato de 12 meses ou mais;
- aviso **3 dias antes** do fim do teste grátis, com data, valor e link para cancelar. Sem aviso, a cobrança não pode começar;
- exigir outro canal para cancelar vira prática abusiva;
- vigência 30 dias após a publicação (algumas notícias falam em 180; o texto oficial diz 30).

**Sugestão:** já nascer cumprindo o PL e dizer no README que é projeto em tramitação.

### Multa e juros no atraso

- **Multa: teto de 2%** da prestação (CDC, art. 52, § 1º). O artigo trata de crédito e financiamento; usar 2% como teto geral para consumidor é a escolha conservadora.
- **Juros: 1% ao mês** como padrão conservador. A [Lei da Usura, art. 5º](https://www.planalto.gov.br/ccivil_03/decreto/d22626.htm) fala em 1% "e não mais". Sem taxa combinada, vale a taxa legal: Selic menos IPCA ([Código Civil, art. 406](https://www.planalto.gov.br/ccivil_03/leis/2002/l10406compilada.htm)). O alcance da Lei da Usura depois da Lei 14.905/2024 é [discutido](https://www.migalhas.com.br/coluna/migalhas-notariais-e-registrais/412753/os-juros-moratorios-convencionais-apos-a-lei-dos-juros-legais).
- **Conta no projeto:** `valor + 2% + (1% / 30 x dias de atraso)`. Exemplo: R$ 100,00 com 15 dias = R$ 100,00 + R$ 2,00 + R$ 0,50 = **R$ 102,50**. Dividir por 30 é convenção minha.
- Aplicar em boleto e Pix avulso. **Nunca** na nova tentativa do Pix Automático.

### Nota fiscal de serviço

- Licença ou cessão de uso de software está no **item 1.05** da [LC 116/2003](https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp116.htm). ISS entre 2% e 5%, conforme o município. O STF afastou o ICMS nesses casos ([ADI 5.659](https://legis.senado.leg.br/norma/34722497)).
- Desde **01/11/2026**, micro e pequenas empresas do Simples emitem NFS-e pelo **Emissor Nacional**, por site ou API ([Receita Federal](https://www.gov.br/receitafederal/pt-br/assuntos/noticias/2026/agosto/simples-nacional-nfs-e-nacional-sera-obrigatoria-para-me-e-epp-a-partir-de-1o-de-novembro-de-2026)). Regras de CBS e IBS para o Simples começam em 01/01/2027.
- **No projeto:** nota simulada, com status próprio (pendente, emitida, cancelada) e o aviso "sem valor fiscal". Alíquota configurável por empresa.
- **Não confirmado:** o momento exato de emitir em plano anual pago adiantado. Deixar configurável e não afirmar regra no README.

---

## 4. Referências de visual

Baremetrics e ChartMogul foram vistas em tela. De Stripe e Chargebee li a documentação; o painel logado exige conta, que não criei.

| Referência | O que copiar |
|---|---|
| [Baremetrics, demo aberta](https://demo.baremetrics.com/) | **A principal.** Cartão com número grande, "de quanto era", selo de variação e linha simples. Coluna direita com a quebra do MRR (novos, expansão, reativação, redução, cancelamento, total) e o feed de pagamentos ao vivo |
| [Baremetrics Forecast](https://demo.baremetrics.com/forecast) | Previsão escrita em frase ("nos próximos 12 meses você deve faturar X de Y clientes") ao lado de barras por mensal e anual |
| [ChartMogul](https://chartmogul.com/platform/) | Barras empilhadas de movimento do MRR e previsão em linha tracejada com dois cenários |
| [Stripe, recuperação](https://docs.stripe.com/billing/revenue-recovery/recovery-analytics) e [métricas](https://docs.stripe.com/billing/subscriptions/view-metrics) | Tela da régua com 4 números: falhou, taxa de falha, recuperado, taxa de recuperação; e a divisão recuperado / em recuperação / perdido. Clicar no gráfico abre os clientes por trás do número |
| [Chargebee, assinaturas](https://www.chargebee.com/docs/billing/2.0/subscriptions/subscriptions) | Lista com status claros: futura, em teste, ativa, não vai renovar, pausada, cancelada. "Não vai renovar" separado de "cancelada" evita confusão |

**Evitar:** a grade de 10 gráficos iguais da Baremetrics. Melhor 4 números, a quebra do MRR e uma lista "precisa de atenção hoje".

**Definições para não errar a conta** (Stripe):
- MRR soma o valor mensal das assinaturas ativas **e em atraso**, sem imposto e sem quem está em teste. Plano anual entra dividido por 12.
- Churn de clientes = cancelados em 30 dias / (ativos há 30 dias + novos no período).

---

## 5. Nomes

Conferi GitHub, App Store Brasil e domínio. **Não consultei o INPI**: serve para portfólio, não para registrar marca.

| Nome | Por quê | Colisões achadas |
|---|---|---|
| **Diacerto** (recomendado) | "Dia certo" de cobrar. Fácil de falar e combina com o Notinha | GitHub: 0. App Store: 0. Os domínios .com.br e .com têm dono, e o .com abre um site chamado "Dia Certo" cujo ramo não identifiquei |
| **Pingamês** | O dinheiro "pinga" todo mês. Mais divertido, menos sério | Nenhum app com o nome. No GitHub só "pinGames", sem relação. .com.br sem registro |
| **Renovio** | De renovação. Soa como produto | Apps pequenos de **reforma de casa** com o mesmo nome. 8 repositórios sem estrelas. .com com dono, .com.br sem registro |

**Descartados:** Mensalino e Mensaleiro (lembram "mensalinho" e "mensalão"), Vintém (já é um gateway Pix aberto), Caderneta (apps de fiado com o mesmo nome), Viramês (app de gastos), Assinaí (já existe no GitHub), Mensalize e Recorre (domínios com site no ar).

---

## As 5 jogadas de maior alavancagem

1. **Relógio simulado.** Botão "avançar 1 dia" que roda agendamento, falha, tentativa das 18h, régua e suspensão na frente do visitante. A Stripe tem [algo parecido](https://docs.stripe.com/billing/testing/test-clocks) para testes. É o que mais impressiona numa demo.
2. **Simulador fiel ao Bacen**, com os status e nomes da API Pix e um teste automatizado para cada regra da seção 2, citando a fonte.
3. **Régua que entende o meio de pagamento.** Pix Automático: até 3 datas em 7 dias, mesmo valor. Boleto: segunda via com multa e juros. Cartão: regra própria.
4. **Troca de plano que mostra a conta antes de confirmar**, com crédito, débito e aviso quando o Pix precisar de nova autorização.
5. **Cancelar em 2 cliques no portal**, com arrependimento de 7 dias e aviso de fim de teste, já no padrão do PL 4.734/2024.

**Risco principal: escopo.** Ordem sugerida: (a) empresas, planos, assinatura e relógio simulado; (b) Pix Automático e régua; (c) painel e portal; (d) boleto, cartão, cupom e nota simulada.

**O que deixar claro no README:** gateway simulado, nenhum dinheiro real, dados fictícios, sem vínculo com o Banco Central.
