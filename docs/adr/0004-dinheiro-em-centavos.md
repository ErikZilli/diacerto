# ADR 0004: dinheiro em centavos inteiros

- Status: aceita
- Data: 2026-12-22

## Decisão
Valores em `BIGINT` de centavos no banco e `int` no código. Arredondamento só na borda (proporcional, juros), com meio para cima, e teste para cada conta.

## Consequências
Sem erro de ponto flutuante em proporcional, multa e juros. A tela formata em R$.
