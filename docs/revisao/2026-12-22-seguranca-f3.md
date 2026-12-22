# Revisão de segurança: Núcleo, fase F3

- Data: 2026-12-22. Revisor: Lupa (jet-revisor). Base: commit `f8cfd4a`. As provas rodaram com os commits seguintes já no lugar (até `3f16427`); neles, dos alvos lidos, só `core/contexto.py` mudou, com 3 linhas.
- Intenção do código revisado: campos de arquivo, HTML, lista e busca no banco, sem o navegador escolher tabela, critério ou caminho de arquivo.
- Escopo: `widget/form/tfile.py`, `tmulti_file.py`, `thtml_editor.py`, `tfield_list.py`, os `TDB*` em `widget/wrapper/`, o `BootstrapFormBuilder` e o CSRF, `service/` e `core/assinatura.py`. Segui o dado até `core/arquivos.py`, `util/html_seguro.py`, `util/adianti_template_handler.py`, `base/` e os campos de escolha.
- O `BootstrapFormBuilder` está em `wrapper/bootstrap_form_builder.py`, não em `widget/wrapper/`.
- Caminhos relativos a `backend/nucleo/`.

## Resumo

| Severidade | Quantidade |
|---|---|
| Crítico | 0 |
| Alto | 1 |
| Médio | 4 |
| Baixo | 6 |

- **Segurança:** corrigir o item 1 antes da primeira tela com `TFile`. O item 2 vem antes de ligar a troca de unidade.
- **Conformidade:** quase toda. Divergem da documentação ou do comportamento esperado os itens 6, 7, 8 e 10.
- **Pior problema:** o `TFile` assina o download de qualquer caminho que esteja no banco (item 1).

**Como foi provado:** "Reproduzido" quer dizer que rodei um script contra o código real, com SQLite temporário fora do repositório. "Por leitura" quer dizer que não executei. Não testei em PostgreSQL. Rodei só os seis arquivos de teste ligados a estes alvos (campos, formulários, wrapper, serviço, assinatura e arquivos, permissão), e todos passaram. Não rodei a suíte inteira.

## Alto

### 1. O `TFile` dá download de qualquer arquivo do servidor cujo caminho esteja na coluna
- **Onde:** `widget/form/tfile.py:97-100` e `:106`, `widget/form/tmulti_file.py:22-24`, `core/arquivos.py:156-167`.
- **O que acontece:** `set_value` recebe um texto, trata como caminho e assina o download. Ninguém confere se o arquivo está em uma pasta de anexos. O `TFile` recusa caminho vindo do navegador, mas a mesma coluna pode ser gravada por outra porta.
- **Reproduzido:** gravei o caminho de um arquivo fora da pasta de anexos na coluna `arquivo`, de dois jeitos: pelo `store` de um `AdiantiRecordService` e por outro formulário, com `TEntry` na mesma coluna. Abri o registro na tela com `TFile`, e o `url` devolvido baixou o arquivo.
- **Impacto:** leitura de arquivo do servidor, como configuração e banco SQLite. Se o `general.seed` (a chave que assina tudo) estiver em um arquivo legível, a pessoa assina a própria busca. Reproduzi essa segunda etapa: com a chave em mãos, um usuário sem nenhum programa leu login e hash de senha da tabela de usuários. No `application.toml` atual a chave vem de variável de ambiente, então ali ela não aparece; um arquivo `.env` no servidor teria o mesmo problema.
- **Condição:** precisa de uma segunda tela ou serviço que grave a coluna como texto. No serviço REST isso é o padrão, porque `ATTRIBUTES` vazio aceita todas as colunas do modelo (`service/adianti_record_service.py:112`). Hoje nenhuma classe em `app/` faz as duas coisas.
- **Correção:**
  1. Em `guardado`, resolver o caminho (`Path.resolve()`) e só assinar se estiver dentro das pastas permitidas em `[files]`. Fora delas, mostrar o nome sem `url` e registrar no log.
  2. Conferir de novo em `arquivo_para_baixar`, com o caminho já resolvido. Incluir ali as pastas de saída e de `load_binary_file` (`tmp/`).
  3. Teste: caminho absoluto, com `..` e link simbólico para fora não geram `url`.

## Médio

### 2. O `signed` da busca continua valendo depois de perder o acesso ou trocar de unidade
- **Onde:** `service/adianti_multi_search_service.py:63`, `service/adianti_autocomplete_service.py:44`, `base/tstandard_seek.py:83`, `core/assinatura.py:52` e `:68`.
- **O que acontece:** a assinatura cobre serviço, método e login. Não tem validade, não guarda a página de origem nem a unidade, e o critério vai congelado dentro dela. É o item 12 da F2, sem correção até aqui, agora em mais dois serviços liberados a qualquer pessoa logada.
- **Reproduzido:** guardei o `signed` de uma busca da unidade 1. Entrei de novo com o mesmo login, na unidade 2 e sem nenhum programa. A tela respondeu 403, mas a busca antiga devolveu os registros da unidade 1.
- **Impacto:** quem mudou de unidade ou perdeu a tela segue consultando os dados antigos, inclusive os cadastrados depois. Só trocar a chave do sistema corta. Subiu de baixo para médio porque atravessa unidade.
- **Correção:** guardar no `signed` a classe da página e a unidade, com validade (8 horas, por exemplo). Em `on_search`, exigir `pode_executar` da página e unidade igual à da sessão. Com o `signed` vencido, a tela precisa ser recarregada, então a mensagem deve dizer isso.

### 3. Chave fora do critério é aceita no envio
- **Onde:** `widget/form/tcombo.py:34-37`, `widget/form/tselect.py:42-45`, herdados por `TDBCombo`, `TDBSelect`, `TDBMultiSearch` e `TDBUniqueSearch`.
- **O que acontece:** o critério vale para o que aparece na tela, não para o que volta. Só o `TCheckList` confere.
- **Reproduzido:** `TDBCombo` e `TDBUniqueSearch` com critério da unidade 1. Enviei a chave 2, da outra unidade. `form.validate()` passou e `get_data()` devolveu `2` nos dois.
- **Impacto:** a pessoa liga o próprio registro a um cliente, plano ou conta de outra unidade. Depois, uma tela que mostre a relação pode expor os dados dele.
- **Conformidade:** está documentado no mapa de classes ("confira a chave antes de gravar, como na origem"). Mesmo assim recomendo mudar, porque depende de cada programador lembrar.
- **Correção:** nos `TDB*`, conferir em `validate()` se cada chave enviada passa no critério, com uma consulta por campo. Nos campos de itens fixos, conferir contra `_items`. Deixar um método para desligar, por causa de lista trocada por `reload`.

### 4. Campo travado aceita valor novo
- **Onde:** `widget/form/tfield.py:77-78` e `:89-91`, `widget/form/tform.py:116-122`.
- **O que acontece:** `set_editable(False)` só muda a tela. `get_data` lê o que veio no pedido como em qualquer campo.
- **Reproduzido:** `TStandardForm` com `custo` travado. Mandei `custo=1` no `on_save` e o banco passou de 30 para 1.
- **Impacto:** preço, situação ou dono mostrados "só para ver" podem ser trocados por quem tem a tela.
- **Correção:** `get_data` não deve ler do pedido um campo travado pelo servidor. O registro lido do banco mantém o valor. Atenção: campo travado e preenchido por outra ação (`send_data`) deixaria de ir, então oferecer uma opção explícita para esse caso. No mínimo, documentar no contrato que `editable` é só visual.

### 5. `TFieldList` não limita a quantidade de linhas
- **Onde:** `widget/form/tfield_list.py:177-189`, `:150-167` e `:242-246`.
- **O que acontece:** cada linha enviada vira uma cópia de cada campo. Com busca no banco, cada linha faz as próprias consultas ao ser desenhada.
- **Reproduzido:** lista com um `TDBUniqueSearch`: 250 linhas levaram 0,22 s, 500 levaram 0,44 s e 1.000 levaram 0,87 s. As 1.000 linhas ocupam 10 KB.
- **Impacto:** o corpo de 2 MB aceita cerca de 200 mil linhas dessas. Pela medida, seriam perto de 3 minutos de servidor em um pedido só (estimativa, não executei). Alguns pedidos assim travam o atendimento.
- **Correção:** limite de linhas no `TFieldList` (`set_max_rows`, padrão 500), conferido em `_enviadas` antes de criar os campos. Buscar os rótulos da coluna inteira em uma consulta.

## Baixo

### 6. Texto do registro é lido como modelo quando a máscara usa método
- **Onde:** `util/adianti_template_handler.py:65-71` seguido de `:84`, chamado por `service/busca.py:55-58`.
- **O que acontece:** `{metodo()}` é trocado primeiro, e o resultado passa pela troca de `{campo}`.
- **Reproduzido:** nome gravado como `x {custo}` e máscara `{apelido()}`, que devolve o nome. A busca mostrou `x 777`, o valor da coluna `custo`. Com a máscara `{nome}` isso não acontece.
- **Impacto:** quem edita o texto lê coluna escondida daquele registro ou de um ligado a ele (`{cliente->cpf}`).
- **Conformidade:** o rótulo do que já está escolhido usa outro caminho (`widget/wrapper/adianti_database_widget_trait.py:81-82`), que não chama método. Por leitura, a máscara `{metodo()}` funciona na busca e sai vazia no campo preenchido.
- **Correção:** trocar tudo em uma passada só, com uma expressão que reconheça método e campo. Usar a mesma função nos dois caminhos.

### 7. O endereço de download mostra o caminho do arquivo no servidor
- **Onde:** `core/arquivos.py:156-159`, usado em `widget/form/tfile.py:100`.
- **Reproduzido:** decodifiquei o `signed` do `url` e li o caminho completo. O mesmo vale para a busca: o `signed` mostra banco, modelo, colunas e os valores do critério.
- **Impacto:** revela a estrutura de pastas e valores usados no filtro. Não permite alterar nada.
- **Conformidade:** contradiz `id_do_arquivo` (`core/arquivos.py:46-48`), que existe para não mostrar onde o arquivo está.
- **Correção:** no download, guardar o caminho na sessão e mandar um código sorteado, ou cifrar o conteúdo. Na busca, basta avisar no mapa de classes: nada secreto dentro do critério.

### 8. CSRF ligado em formulário aninhado é ignorado
- **Onde:** `wrapper/bootstrap_form_builder.py:118-121` e `:197-200`.
- **O que acontece:** os campos de dentro passam para o formulário de fora, mas a exigência do código não.
- **Reproduzido:** formulário interno com `enable_csrf_protection()`. O `validate()` do externo passou sem código nenhum.
- **Impacto:** pequeno, porque o engine já recusa pedido de outro site pelo cabeçalho. O problema é a falsa sensação de proteção.
- **Correção:** em `_linha`, ligar o CSRF no formulário de fora quando o de dentro tiver, ou lançar erro.

### 9. O código CSRF só é conferido em `validate()` e não muda no login
- **Onde:** `wrapper/bootstrap_form_builder.py:180-184` e `:197-200`, `registry/tsession.py:123-130`.
- **Reproduzido:** um método que chama só `get_data()` roda sem código. O código criado antes de um novo login na mesma sessão continuou valendo depois dele.
- **Impacto:** pequeno, pelo mesmo motivo do item 8.
- **Correção:** documentar que quem não chama `validate()` precisa chamar `validate_csrf_token`. Em `TSession.regenerate`, apagar as chaves `csrf_token_*`.

### 10. Arquivo obrigatório passa com código inventado
- **Onde:** `widget/form/tfile.py:84-90`, `base/adianti_file_save_trait.py:39-42`.
- **Reproduzido:** `TFile` com `TRequiredValidator`. Enviei `{"file_id": "inventado"}` e a validação passou.
- **Impacto:** o registro é gravado sem o anexo exigido. Não dá acesso a arquivo de ninguém: o `file_id` é comparado com o que está no banco. Um `upload_id` inventado também passa na validação, mas por leitura é barrado ao salvar.
- **Correção:** em `save_file`, se veio `file_id` e ele não for o do arquivo gravado, lançar erro.

### 11. A busca aceita lista enorme de chaves e ignora o mínimo de letras
- **Onde:** `service/adianti_multi_search_service.py:76-78`, `widget/wrapper/tdb_multi_search.py:85`, `service/busca.py:17` e `:33`.
- **Reproduzido:** 100 mil chaves em `value` deram erro 500 do banco (`too many SQL variables`). O valor `%` devolveu todos os registros do critério, embora o componente peça 3 letras.
- **Impacto:** erro 500 à vontade e cópia mais fácil da lista, até 1.000 registros por pedido. Não sai do critério.
- **Correção:** recusar mais de 1.000 chaves, conferir no servidor o `min_length` do componente e tratar `%` e `_` digitados como texto comum.

## O que está certo

**Testado agora**
- `signed` adulterado, ausente, de outro serviço ou de outro login: 403. Sem login: 401.
- `assinar`, `guardar` e `assinar_busca` pela rede: 404.
- Modelo, coluna, máscara e critério mandados junto do `signed` são ignorados.
- Texto com aspas, `(SELECT`, `NOESC:`, objeto ou lista aninhada na busca: nenhum resultado, sem SQL.
- Procurar por chave respeita o critério e a exclusão lógica. O rótulo de chave fora do critério não aparece.
- Caminho em texto direto no `TFile`: recusado. `url` e chave a mais no objeto são descartados.
- `THtmlEditor`: script, evento, `javascript:` disfarçado, `data:` em link, SVG, estilo, formulário e iframe saíram limpos. Entradas de até 200 KB com marcas aninhadas levaram menos de 0,1 s.
- CSRF: sem código, código errado ou em lista, tudo recusado. GET que grava e POST sem cabeçalho: 403.
- `AdiantiRecordService`: `store` em registro excluído e filtro por coluna inventada foram recusados.

**Por leitura**
- `TFieldList` só devolve os campos declarados, então chave inventada não chega ao banco. `_row_data` é a exceção: chega cru na ação e deve ser tratado como dado do navegador.
- `TPassword` não devolve o valor, nem dentro da lista.
- Os `TDB*` copiam o critério antes de usar.
- A assinatura é conferida em tempo constante e o conteúdo só é lido depois.

## Ordem sugerida
1. Item 1, com teste de caminho fora da pasta.
2. Item 2, junto com o `signed` do `TStandardSeek`.
3. Itens 3 e 4. Mudam comportamento herdado da origem, então pedem uma decisão técnica registrada.
4. Itens 5 e 11, os limites.
5. Itens 6 a 10.

Pendentes da F2: não achei commit de correção para os itens 12 a 18. O 12 virou o item 2 daqui.
