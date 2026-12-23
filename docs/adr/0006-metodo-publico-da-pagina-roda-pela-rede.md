# ADR 0006: método público escrito na página roda pela rede

- Status: aceita
- Data: 2026-12-22
- Decisão: orquestrador do projeto, sobre o item 5 da revisão de segurança (`docs/revisao/2026-12-22-seguranca-f2.md`).

## Contexto
O navegador pede `class` e `method`, e o Núcleo executa. A revisão apontou que um método público escrito na página da aplicação roda sem nenhuma marca, e que `methods` na sessão só tira o que está listado. A alternativa era exigir `@metodo_web` em todo método chamado pela rede.

## Decisão
Mantemos a regra do framework de origem. Um método roda pela rede quando as três condições valem:
1. A classe está liberada para a pessoa: é pública, está em `programs` na sessão ou passa em `set_action_verification`. Fora disso, nega.
2. O método foi escrito na página da aplicação e o nome não começa com `_`.
3. O método não está restrito em `methods[classe][metodo] = False`.

Três casos nunca rodam pela rede, mesmo com a classe liberada:
- **Método herdado do framework**, como `set_criteria` ou `export_to_csv`. A exceção é a lista fechada dos marcados com `@metodo_web`, que são as ações das páginas prontas (`on_reload`, `on_save`, `delete`). Sobrescrever na aplicação um método sem marca também não o libera.
- **Nome que começa com `_`**, escrito onde for.
- **Método que não aceita ser chamado só com os parâmetros do pedido** (acrescentado em 2026-12-23), como `SearchBox.get_programs()`: é função de apoio, e a resposta é 403. O auxiliar que aceita um parâmetro continua precisando do `_`.

## Por quê
- As telas do template funcionam assim: `onAprovar`, `onExportar` e outros não têm marca. Exigir a marca quebraria cada tela portada até alguém lembrar dela.
- A permissão do template é por programa, com restrição por método. Mudar o padrão pediria outra tela de cadastro de permissões.
- O risco maior era o herdado, que o programador não vê na própria página. Esse está fechado.

## Consequências
- Quem escreve uma página precisa saber: auxiliar que não é ação da tela começa com `_`. Sem isso, quem tem a página consegue chamá-lo.
- Método novo em página já liberada fica liberado junto. Para restringir, cadastrar em `methods`.
- Restringir vale para a operação inteira: sem `on_delete` não há `delete` nem exclusão de vários; sem `on_reload` a lista não abre, não busca e não exporta.
- `tests/test_permissao.py` guarda a lista fechada dos herdados. Marcar mais um exige mudar o teste.
