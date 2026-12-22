# Revisão de segurança: Núcleo, fase F2

- Data: 2026-12-22. Revisor: Lupa (jet-revisor). Base: commit `9e31399`, sem mudança local em `backend/`.
- Intenção do código revisado: atender páginas Python pela rede com permissão padrão negar, sem o navegador escolher classe, SQL ou caminho de arquivo.
- Escopo: `core/permissao.py`, `core/assinatura.py`, `core/arquivos.py`, `engine/app.py` e a camada SQL. Segui o dado até `base/`, `trecord.py`, `trepository.py` e `core/adianti_core_application.py`, porque é lá que os problemas aparecem.
- Caminhos relativos a `backend/nucleo/`.

## Resumo

| Severidade | Quantidade |
|---|---|
| Crítico | 1 |
| Alto | 3 |
| Médio | 7 |
| Baixo | 7 |

- **Segurança:** precisa de correção antes de qualquer tela com login real.
- **Conformidade:** parcial. Divergem do pedido ou da documentação os itens 2, 4, 5 e 14.
- **Pior problema:** o nome de um arquivo enviado roda como SQL (item 1).

**Como foi provado:** "Reproduzido" quer dizer que rodei um script contra o código real, com SQLite temporário fora do repositório. "Por leitura" quer dizer que não executei. Não testei em PostgreSQL e não rodei a suíte do projeto.

## Crítico

### 1. O nome do arquivo enviado é executado como SQL
- **Onde:** `base/adianti_file_save_trait.py:117` e `:237`, `database/tdatabase.py:96`, `database/valores.py:54-57`.
- **O que acontece:** `save_binary_file` grava o nome com `TDatabase.update_data`, que chama `set_row_data` sem `literal=True`. Texto que começa com `(SELECT` entra cru. O `filter_input` não protege, porque o nome vem do multipart, e o `nome_seguro` deixa parênteses e espaços passarem.
- **Reproduzido:** enviei um arquivo chamado `(SELECT senha FROM usuario WHERE id=1)`. A coluna do nome recebeu o hash da senha do admin, que volta para a tela como `file_name`.
- **Impacto:** quem tem acesso a um formulário com esse campo lê qualquer valor do banco, inclusive de outra unidade.
- **Alcance hoje:** nenhuma tela do repositório usa `save_binary_file` ainda. Campo que limita extensão dificulta o ataque, porque o nome precisa terminar na extensão aceita.
- **Correção:**
```python
# tdatabase.py, update_data
sql.set_row_data(coluna, valor, literal=True)
```
  Quem precisar de SQL cru no `update_data` deve pedir de forma explícita. Teste de regressão: enviar o nome acima e conferir que ele é gravado como texto.

## Alto

### 2. Busca com transformador aceita SQL do usuário
- **Onde:** `base/adianti_standard_collection_trait.py:109-113`.
- **O que acontece:** com `filter_transformer`, o filtro nasce com `literal=False`. O `filter_input` só apaga o texto que **começa** com `(SELECT` ou `NOESC:`. Um espaço na frente passa, o transformador tira o espaço, e o valor vira SQL.
- **Reproduzido:** filtro com operador `=` e `lambda v: v.strip()`. Com ` (SELECT ... LIKE 'HASH%')` a lista trouxe 1 linha; com `'ZZZ%'`, nenhuma. Dá para descobrir a senha letra por letra.
- **Limite:** com operador `like` não ocorre, porque o valor ganha `%` na frente.
- **Conformidade:** contraria `docs/framework/mapa-de-classes.md`, "o texto digitado na busca é sempre dado, nunca SQL".
- **Correção:** usar `literal=True` sempre. Se um transformador precisar de SQL, que devolva um `TFilter` ou `TSqlSelect` pronto, nunca um texto.

### 3. O critério da lista não vale para editar nem excluir
- **Onde:** `base/carga.py:134-135`, `base/adianti_standard_list_trait.py:53-56` e `:84-86`. O `on_edit` do formulário (`base/adianti_standard_form_trait.py:101`) também só olha a chave.
- **O que acontece:** `set_criteria` limita o que a lista mostra, mas `delete`, `delete_collection` e `on_inline_edit` buscam o registro só por `key`, que vem do navegador.
- **Reproduzido:** lista com critério `unit_id = 1`. Pedi `key=2`, da unidade 2: a célula foi alterada e o registro foi excluído, ambos com HTTP 200.
- **Impacto:** quem usa `set_criteria` para separar unidade ou dono tem vazamento de escrita entre unidades. Modelo com `PREFILTERS` está protegido.
- **Correção:** nas três ações, carregar pelo critério da página somado à chave (o `on_select` do `TStandardSeek` já faz assim) e recusar se não achar. Documentar que separação por unidade se faz com `PREFILTERS`, e que o formulário precisa da mesma regra.

### 4. O limite de tamanho do pedido pode ser furado sem login
- **Onde:** `engine/app.py:227-233`, usado em `:247-248` e `:154-156`.
- **O que acontece:** o código confia que o corpo não passa do `Content-Length`. Se o pedido traz também `Transfer-Encoding: chunked`, o `h11` ignora o `Content-Length`. O ambiente atual usa `h11`, porque o `httptools` não está instalado.
- **Reproduzido:** com `Content-Length: 10` e corpo em pedaços, o servidor leu 20.971.522 bytes para a memória. O limite é 2.097.152. A leitura vem antes da permissão, então o 401 só sai depois.
- **Impacto:** qualquer pessoa derruba o processo por memória. No `/engine/upload` a mesma checagem protege o disco (por leitura, não testei essa rota).
- **Correção:** recusar com 400 quando houver `Transfer-Encoding` e, além disso, somar os bytes em `request.stream()` e parar ao passar do limite. No upload, fazer a contagem em um middleware ASGI, antes de `request.form()`. Repetir o limite no proxy.

## Médio

### 5. Dentro da classe liberada, o padrão é permitir
- **Onde:** `core/permissao.py:67-68` e `:96-97`.
- **O que acontece:** (a) método público escrito na aplicação roda pela rede sem marca; (b) `methods` só tira o que está listado.
- **Reproduzido:** com `on_delete: False`, o `delete` deu 403, mas `delete_collection` excluiu o registro. Um auxiliar sem marca, `recalcular_tudo`, rodou. Com `on_reload: False`, abrir a classe sem método ainda carregou a lista.
- **Conformidade:** diverge do pedido ("método sem marca não pode rodar pela rede"). Está documentado como escolha igual à da origem em `mapa-de-classes.md`, então é **decisão a confirmar**.
- **Correção:** exigir `@metodo_web` também na aplicação. Se a regra da origem ficar, ao menos fazer `delete_collection` exigir também `on_delete`, tratar "sem método" como `on_reload` nas listas e avisar no log de partida quais métodos sem marca estão expostos.

### 6. `execute` pula a permissão ligada e o filtro de entrada
- **Onde:** `core/adianti_core_application.py:123-128` e `:155-160`. A checagem existe só em `_exigir_metodo` (`:146-152`), que apenas `_atender` chama.
- **Reproduzido:** com `on_delete: False`, `execute("DocList", "delete", ..., "rest")` excluiu o registro.
- **Impacto:** nenhuma rota usa isso hoje. Quando o REST entrar, vira alto: ignora `exige_permissao_de` e também não passa por `filter_input`, o que abre SQL por `where(...)`.
- **Correção:** chamar `_exigir_metodo` em `execute` quando `endpoint != "cli"` e filtrar `request` no mesmo ponto.

### 7. O cache devolve registro excluído
- **Onde:** `database/trepository.py:182-183`, `database/trecord.py:466-473` e `:484`. Mesmo padrão em `find_cache` (`trecord.py:774-776`), por leitura.
- **Reproduzido:** em modelo com `DELETEDAT` e `CACHECONTROL`, `find(4)` devolveu `None`. Depois de `find(4, True)` ou de `with_trashed().load()`, `find(4)` passou a devolver o excluído.
- **Impacto:** uma tela de lixeira faz o registro reaparecer para todos, porque o cache é do processo.
- **Correção:** não gravar no cache quando `_trashed` estiver ligado ou quando a coluna `DELETEDAT` vier preenchida. Em `find_cache`, incluir `with_trashed` na chave.

### 8. Dá para gravar por cima de registro excluído
- **Onde:** `database/trecord.py:344-349`, `:367`, `:414` e `:511-522`.
- **Reproduzido:** `on_edit` do registro excluído respondeu "não encontrado", mas `on_save` com o mesmo `id` alterou o nome. `delete_collection` trocou a data e o autor da exclusão original.
- **Impacto:** o histórico da exclusão pode ser adulterado por quem só tem a tela comum.
- **Correção:** em `_atualizar` e `delete`, somar `DELETEDAT IS NULL` ao critério, salvo com `_trashed`. Em `store`, recusar quando a chave existir só como excluída.

### 9. Nome de coluna entra cru no SQL
- **Onde:** `database/tsql_insert.py:46`, `database/tsql_multi_insert.py:42`, `database/tsql_update.py:49`. A porta de entrada é `from_array` (`database/trecord.py:291-297`).
- **Reproduzido:** `Doc.create({"id": 9, "nome) SELECT 9, senha FROM usuario --": "x"})` gravou o hash da senha em `nome`.
- **Impacto:** o Núcleo não passa parâmetro cru para `from_array` (`TForm.get_data` só lê os campos do formulário). Mas `Modelo.create(param)` é um uso natural, e as chaves do JSON são do usuário. `filter_input` só limpa valores, não chaves.
- **Correção:** validar o nome em `set_row_data` e `add_row_values` com expressão de identificador (`\w+`, com aspas opcionais) e lançar erro. `add_attribute` já protege quem declara as colunas.

### 10. O marcador `:[valor]:` não isola o valor
- **Onde:** `database/valores.py:17` e `:59`.
- **O que acontece:** o marcador existe para pôr um valor como parâmetro dentro de SQL cru, mas um valor que contenha `]:` fecha o marcador antes da hora.
- **Reproduzido:** com o valor `x]: OR 1=1 OR nome = :[x`, a consulta passou de 0 para 3 registros.
- **Impacto:** só atinge código da aplicação que use `NOESC:` com dado do usuário. Nenhum ponto do Núcleo faz isso hoje.
- **Correção:** oferecer uma forma com valores separados, por exemplo `TExpressaoSql("... = :nome", {"nome": valor})`, e documentar que `:[...]:` não serve para dado do usuário.

### 11. Ordenar por coluna que a tela não mostra
- **Onde:** `database/tcriteria.py:100-104` e `base/carga.py:83`.
- **O que acontece:** a expressão barra injeção, mas aceita qualquer coluna da tabela.
- **Reproduzido:** `order=custo`, coluna fora do datagrid, mudou a ordem das linhas nos dois sentidos.
- **Impacto:** a ordem revela o valor relativo de coluna escondida, como custo, salário ou hash. Quem consegue criar registros compara até chegar ao valor.
- **Correção:** em `on_reload`, aceitar só colunas do datagrid, as de `_order_commands` e a ordem padrão. O `TStandardSeek` já restringe.

## Baixo

### 12. Assinatura da busca não vence e sobrevive à perda de acesso
- **Onde:** `base/tstandard_seek.py:83`, `core/assinatura.py:51`.
- **Reproduzido:** gerei o `signed` com acesso à página, entrei de novo com o mesmo login e sem nenhum programa, e a busca continuou lendo o modelo.
- **Correção:** assinar com validade (8 horas, por exemplo) e incluir a página de origem, conferindo a permissão dela no `on_setup`.

### 13. O critério da busca acumula na sessão
- **Onde:** `base/tstandard_seek.py:124`, `:131-135` e `:189-191`.
- **Reproduzido:** busquei "meu", depois "outro", depois vazio: a lista ficou presa no filtro anterior. O código altera o próprio objeto guardado na sessão.
- **Impacto:** é defeito de funcionamento. Os filtros só se somam, então não vi vazamento.
- **Correção:** usar `.clone()` antes de alterar, nos dois métodos.

### 14. A casca entrega usuário e avisos sem login
- **Onde:** `engine/app.py:145-147` e `:190-206`.
- **Reproduzido:** `GET /engine/shell` sem sessão devolveu `user` e `notifications` como a função `casca` montou. Só `menu` e `home` são filtrados; `user.menu` não é (por leitura).
- **Correção:** sem `logged`, tirar `user`, `notifications` e `toolbar`. Filtrar também `user.menu`. Hoje a casca do exemplo tem só dado fictício.

### 15. O upload lê o arquivo antes de conferir a permissão
- **Onde:** `engine/app.py:156-164`. Por leitura.
- **Impacto:** visitante faz o servidor receber até o limite por pedido. Além disso, a `class` da query não é comparada com a `page` assinada (`core/arquivos.py:79` e `:105`), então a permissão conferida pode ser a de outra classe.
- **Correção:** conferir a permissão antes de `request.form()` e recusar quando `regra["page"] != classe`. Limitar envios pendentes por sessão.

### 16. Lista de extensões perigosas incompleta
- **Onde:** `core/arquivos.py:25-28`. Por leitura.
- **Impacto:** faltam `html`, `svg`, `hta`, `lnk`, `asp`, `aspx`, `jsp` e `pht`. O download do Núcleo força anexo, então o risco só existe se a pasta de destino for servida direto pelo servidor web.
- **Correção:** completar a lista, exigir extensões aceitas por padrão e documentar que a pasta não pode ser pública.

### 17. Endereço do sistema vem do cabeçalho `Host`
- **Onde:** `engine/app.py:92`, `core/adianti_core_application.py:350-352`. Por leitura.
- **Impacto:** se `get_system_url` for usado em e-mail (recuperar senha, por exemplo), um `Host` falso leva a pessoa a outro site.
- **Correção:** ler o endereço de `general.url` na configuração e usar `TrustedHostMiddleware`.

### 18. Sessões vencidas só são limpas na partida
- **Onde:** `engine/app.py:83`. Por leitura.
- **Impacto:** a sessão vencida não é aceita, mas ocupa memória ou disco até reiniciar. Também não há prazo máximo para sessão em uso contínuo.
- **Correção:** rodar `gc()` de tempos em tempos e guardar a data de criação, com um teto.

## O que está certo

Testado agora:
- GET não exclui (403) e POST sem `X-Requested-With` é recusado (403).
- Método do framework sem marca (`set_criteria`) e `__init__` respondem 404.
- Classe fora de `programs` responde 403 antes de revelar se existe.
- Sem espaço na frente, `(SELECT` é apagado pelo `filter_input`.

Por leitura:
- **Classe arbitrária:** o carregador só importa do índice de arquivos da aplicação e recusa classe interna e `TRecord`. Não há `eval` nem `pickle`.
- **Upload:** `upload_id` tem 192 bits, formato conferido, uso único com troca atômica e vínculo com sessão, classe e campo.
- **Caminho de arquivo:** o download só abre caminho assinado, por uma hora, e a exclusão só apaga dentro da pasta do registro. `TPage.open_file` confia no caminho que a página passar: nunca usar dado do usuário ali.
- **Sessão:** id desconhecido é trocado, cookie `HttpOnly`, `SameSite=Lax` e `Secure` por padrão.
- **SQL:** valores comuns vão como parâmetro, `direction` só aceita `asc` e `desc`, e `offset` é convertido para inteiro.
- **`PREFILTERS`:** falham fechado sem unidade na sessão e entram entre parênteses, então um `OR` não os contorna.
- **`from_url`:** o cliente React marca o pedido que nasce do endereço (`frontend/src/engine/cliente.ts:37`), e o servidor recusa método que grava.

## Ordem sugerida
1. Itens 1, 2 e 9 juntos: são a mesma raiz, texto do usuário lido como SQL. A saída definitiva é trocar os prefixos `(SELECT` e `NOESC:` por um tipo próprio, que o JSON nunca consegue criar.
2. Item 4, antes de expor o servidor na internet.
3. Itens 3 e 8.
4. Decidir o item 5 e, antes do REST, corrigir o 6.
