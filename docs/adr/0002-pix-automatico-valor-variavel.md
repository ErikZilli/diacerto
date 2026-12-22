# ADR 0002: recorrência do Pix Automático sempre de valor variável

- Status: aceita
- Data: 2026-12-22

## Contexto
No Pix Automático de valor fixo, cobrança com valor diferente é rejeitada e mudar o valor exige nova autorização do pagador (GUIA 3.8.1, 4). O Diacerto tem troca de plano, cupom e proporcional.

## Decisão
Toda recorrência nasce de valor variável, com piso opcional da empresa. O pagador pode definir um teto, que a empresa não vê (GUIA 2.2.2).

## Consequências
- Troca de plano sem nova autorização.
- Cobrança acima do teto é rejeitada: a tela orienta aumentar o limite ou pagar avulso.
- A API nunca expõe o teto para a empresa; ele vive só no simulador.
