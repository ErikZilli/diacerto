# ADR 0005: portar o Adianti Framework para Python + React (Núcleo)

- Status: aceita
- Data: 2026-12-22
- Nota (2026-12-23): o molde ganhou repositório próprio, o Pylar. Muda o item 5: ele é publicado à parte, nos mesmos termos da licença de origem, como pede a cláusula 7. O primeiro sistema feito com ele fica em outro repositório.
- Decisão do Erik: usar o Template do Adianti 100% como molde e transformar o framework inteiro em Python + React antes do primeiro sistema.

## Decisão
1. **UI dirigida pelo servidor:** páginas são classes Python (`TPage`) que montam componentes; o servidor devolve JSON e o React desenha. Mantém o jeito Adianti de programar.
2. **Mesmos nomes de classe** e métodos públicos equivalentes em snake_case.
3. **Banco:** camada própria `TTransaction`, `TRecord`, `TRepository`, `TCriteria`, `TFilter` e `TSql*`, síncrona como a original, com drivers PostgreSQL (psycopg 3) e SQLite. O FastAPI roda o engine em threadpool.
4. **Starter do João (ADR 0001):** fica com a infraestrutura (Docker Compose, Celery com Beat, Redis, CI, ruff, mypy, padrões de segurança do login). A camada de dados e de páginas vem do Núcleo, no lugar do SQLModel.
5. **Licença:** crédito "derivado do Adianti Framework" no README e nos arquivos portados, nome próprio sem "Adianti", Núcleo dentro do projeto e não publicado como ferramenta separada.

## Consequências
- Escopo bem maior: 195 classes e ~80 telas do template antes do primeiro sistema.
- Ganho de portfólio: mostra domínio do framework de origem e de duas pilhas.
- Nenhum código do Núcleo lê a hora do sistema direto: ela vem de `nucleo.core.relogio`, para o teste e a simulação poderem mudá-la.
