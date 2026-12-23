// Seção 19 do contrato: os acréscimos da F3.
import { fireEvent, screen, waitFor, within } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import type { Comando, No } from '../../lib/nucleo-react/engine/contrato.ts';
import { registrarFuncao } from '../../lib/nucleo-react/engine/funcoes.ts';
import { abrir, comErros, no, pagina, soComandos } from './apoio.tsx';

const el = (tag: string, children: No['children'], attributes = {}) => no('TElement', { tag, attributes }, children);
const ultimo = (t: ReturnType<typeof abrir>) => t.pedidos.at(-1)!;
const rotulo = (value: string) => [no('TLabel', { value })];
const construtor = (rows: unknown[], extra = {}) => no('BootstrapFormBuilder', { name: 'f', pages: [{ title: null, rows }], ...extra });
/** Cada clique em "Rodar" recebe a próxima lista de comandos. */
async function mostrar(pecas: No[], ...listas: Comando[][]) {
  const t = abrir(pagina([...pecas, no('TButton', { label: 'Rodar', action: { class: 'X', method: 'rodar', static: true } })]), ...(listas.length ? listas : [[]]).map((l) => soComandos(...l)));
  const botao = await screen.findByRole('button', { name: 'Rodar' });
  return { ...t, rodar: () => t.usuario.click(botao) };
}

describe('campos', () => {
  it('change_function e exit_function recebem o valor novo, com ou sem ação', async () => {
    const [mudou, saiu] = [vi.fn(), vi.fn()];
    registrarFuncao('mudou', mudou);
    registrarFuncao('saiu', saiu);
    const t = await mostrar([no('TForm', { name: 'f' }, [
      no('TCombo', { name: 'pacote', label: 'Pacote', items: [['g', 'Grande'], ['m', 'Médio']], change_function: 'mudou' }),
      no('TEntry', { name: 'nome', label: 'Nome', exit_function: 'saiu' }),
      no('TDate', { name: 'dia', label: 'Dia', change_function: 'mudou' }),
      no('TCheckGroup', { name: 'dias', label: 'Dias', items: [['1', 'Seg'], ['2', 'Ter']], change_function: 'mudou' }),
    ])]);
    await t.usuario.selectOptions(screen.getByLabelText('Pacote'), 'm');
    expect(mudou).toHaveBeenLastCalledWith('m');
    await t.usuario.type(screen.getByLabelText('Nome'), 'Ana');
    expect(saiu).not.toHaveBeenCalled();
    await t.usuario.type(screen.getByLabelText('Dia'), '22122026');
    expect(saiu).toHaveBeenLastCalledWith('Ana');
    expect(mudou).toHaveBeenCalledTimes(2);
    expect(mudou).toHaveBeenLastCalledWith('22/12/2026');
    await t.usuario.click(screen.getByLabelText('Ter'));
    expect(mudou).toHaveBeenLastCalledWith(['2']);
  });

  it('field_state hide some com a linha inteira do campo, e o erro dele vira mensagem', async () => {
    const estado = (field: string, state: 'show' | 'hide'): Comando => ({ command: 'field_state', form: 'f', field, state });
    const t = abrir(pagina([construtor([
      { slots: [rotulo('CPF'), [no('TEntry', { name: 'cpf' })], rotulo('RG'), [no('TEntry', { name: 'rg' })]] },
      { slots: [rotulo('CNPJ'), [no('TEntry', { name: 'cnpj' })]], hidden: true },
    ], { actions: [no('TButton', { label: 'Salvar', action: { class: 'X', method: 'salvar', post: true, static: true } })] })]),
    soComandos(estado('cpf', 'hide'), estado('cnpj', 'show')), comErros({ form: 'f', fields: { cpf: ['O campo CPF é obrigatório'] } }), soComandos(estado('rg', 'show')));
    expect(await screen.findByLabelText('CPF')).toBeVisible();
    expect(screen.getByLabelText('CNPJ')).not.toBeVisible();
    const salvar = screen.getByRole('button', { name: 'Salvar' });
    await t.usuario.click(salvar);
    await waitFor(() => expect(screen.getByLabelText('CPF')).not.toBeVisible());
    expect(screen.getByLabelText('RG')).not.toBeVisible();
    expect(screen.getByLabelText('CNPJ')).toBeVisible();
    await t.usuario.click(salvar);
    expect(await screen.findByRole('dialog')).toHaveTextContent('O campo CPF é obrigatório');
    expect(ultimo(t).corpo.form!.data).toHaveProperty('cpf', '');
    await t.usuario.click(within(screen.getByRole('dialog')).getAllByRole('button').at(-1)!);
    await t.usuario.click(salvar);
    await waitFor(() => expect(screen.getByLabelText('CPF')).toBeVisible());
  });

  it('TEntry completa pelo serviço, por pedaço, e pelo teclado', async () => {
    const t = abrir(pagina([no('TForm', { name: 'f' }, [
      no('TEntry', { name: 'cidade', label: 'Cidade', completion_service: { class: 'S', method: 'on_search', params: { signed: 'abc' } }, delimiter: ',' }),
    ])]), { version: 1, page: null, commands: [], errors: null, data: ['São Paulo', 'São José'] });
    const campo = await screen.findByLabelText('Cidade');
    await t.usuario.type(campo, 'Içara, sao p');
    await waitFor(() => expect(ultimo(t).corpo.params).toEqual({ signed: 'abc', value: 'sao p' }));
    // O serviço já filtrou: a lista aparece como veio.
    expect(await screen.findAllByRole('option')).toHaveLength(2);
    await t.usuario.keyboard('{ArrowDown}{ArrowDown}{Enter}');
    expect(campo).toHaveValue('Içara, São José');
    expect(screen.queryByRole('option')).toBeNull();
  });

  it('TEntry com lista fixa filtra sem acento, fecha com Esc e aceita texto livre', async () => {
    const t = await mostrar([no('TForm', { name: 'f' }, [no('TEntry', { name: 'cidade', label: 'Cidade', completion: ['Içara', 'Criciúma'] })])],
      [{ command: 'reload_completion', form: null, field: 'cidade', items: ['Rincão'] }]);
    const campo = screen.getByLabelText('Cidade');
    await t.usuario.type(campo, 'ica');
    await t.usuario.click(await screen.findByRole('option', { name: 'Içara' }));
    expect(campo).toHaveValue('Içara');
    await t.usuario.clear(campo);
    await t.usuario.type(campo, 'cri');
    await t.usuario.keyboard('{Escape}');
    expect(screen.queryByRole('option')).toBeNull();
    expect(campo).toHaveValue('cri');
    await t.rodar();
    await t.usuario.clear(campo);
    await t.usuario.type(campo, 'rin');
    expect(await screen.findByRole('option', { name: 'Rincão' })).toBeInTheDocument();
  });

  it('change_mask troca a máscara e reformata o que já estava escrito', async () => {
    const t = await mostrar([no('TForm', { name: 'f' }, [no('TEntry', { name: 'doc', label: 'Documento', mask: '999.999.999-99', value: '123.456.789-01' })])],
      [{ command: 'change_mask', form: 'f', field: 'doc', mask: '99.999.999/9999-99' }]);
    await t.rodar();
    await waitFor(() => expect(screen.getByLabelText('Documento')).toHaveValue('12.345.678/901'));
    await t.usuario.type(screen.getByLabelText('Documento'), '234');
    expect(screen.getByLabelText('Documento')).toHaveValue('12.345.678/9012-34');
  });

  it('TLabel esconde o valor, e aceita largura e alinhamento', async () => {
    const t = await mostrar([no('TLabel', { value: 'R$ 10,00', toggle_visibility: true, align: 'right', width: 120 })]);
    expect(screen.queryByText('R$ 10,00')).toBeNull();
    await t.usuario.click(screen.getByRole('button', { name: 'Mostrar valor' }));
    expect(screen.getByText('R$ 10,00')).toHaveStyle({ textAlign: 'right', width: '120px' });
  });

  it('>>> abre grupo e ### trava a opção, na lista comum e na com busca', async () => {
    const items = [['>>>1', 'Loja'], ['a', 'Balcão'], ['###b', 'Caixa'], ['>>>2', 'Escritório'], ['c', 'Compras']];
    const t = await mostrar([no('TForm', { name: 'f' }, [
      no('TCombo', { name: 'x', label: 'Comum', items, default_option: false }), no('TCombo', { name: 'y', label: 'Busca', items, search: true }), no('TSelect', { name: 'z', label: 'Vários', items }),
    ])]);
    const comum = screen.getByLabelText('Comum');
    expect(comum).toHaveValue('a');
    expect(within(comum).getByRole('group', { name: 'Escritório' })).toContainElement(within(comum).getByRole('option', { name: 'Compras' }));
    expect(within(comum).getByRole('option', { name: 'Caixa' })).toBeDisabled();
    expect(within(screen.getByLabelText('Vários')).getAllByRole('group')).toHaveLength(2);

    const busca = screen.getByLabelText('Busca');
    await t.usuario.click(busca);
    const lista = screen.getByRole('listbox', { name: '' });
    expect(within(lista).getAllByRole('option').map((o) => o.textContent)).toEqual(['Balcão', 'Caixa', 'Compras']);
    await t.usuario.click(within(lista).getByRole('option', { name: 'Caixa' }));
    expect(busca).toHaveValue('');
    // As setas pulam o título e a opção travada.
    await t.usuario.keyboard('{ArrowDown}{Enter}');
    expect(busca).toHaveValue('Compras');
    await t.usuario.clear(busca);
    await t.usuario.type(busca, 'comp');
    expect(screen.getByText('Escritório', { selector: 'li' })).toBeInTheDocument();
    expect(screen.queryByText('Loja', { selector: 'li' })).toBeNull();
  });

  it('TFieldList: field_list inclui e limpa linhas', async () => {
    const lista = no('TFieldList', { name: 'itens', label: 'Itens', fields: [{ label: 'Nome', field: no('TEntry', { name: 'nome' }) }], rows: [{ nome: 'A' }, { nome: 'B' }, { nome: 'C' }] });
    const t = await mostrar([no('TForm', { name: 'f' }, [lista])],
      [{ command: 'field_list', field: 'itens', op: 'add_rows', rows: 2 }], [{ command: 'field_list', field: 'itens', op: 'clear_rows', start: 1, length: 2 }], [{ command: 'field_list', field: 'itens', op: 'clear_rows' }]);
    const valores = () => within(screen.getByRole('group', { name: 'Itens' })).getAllByRole('textbox').map((c) => (c as HTMLInputElement).value);
    await t.rodar();
    await waitFor(() => expect(valores()).toEqual(['A', 'B', 'C', '', '']));
    await t.rodar();
    await waitFor(() => expect(valores()).toEqual(['A', '', '']));
    await t.rodar();
    await waitFor(() => expect(valores()).toEqual(['']));
  });
});

describe('formulário e janela', () => {
  it('TButton close_window manda os dados e fecha só a janela de cima', async () => {
    const janela = no('TPage', {}, [no('TForm', { name: 'pergunta' }, [
      no('TEntry', { name: 'motivo', label: 'Motivo' }), no('TButton', { label: 'Confirmar', close_window: true, action: { class: 'X', method: 'confirmar', post: true, static: true } }),
    ])]);
    const t = await mostrar([], [{ command: 'open_window', page: { class: 'TInputDialog', title: 'Cancelar', target: 'window', window: { width: 500 }, tree: janela } }], []);
    await t.rodar();
    await t.usuario.type(await screen.findByLabelText('Motivo'), 'mudou');
    await t.usuario.click(screen.getByRole('button', { name: 'Confirmar' }));
    await waitFor(() => expect(screen.queryByLabelText('Motivo')).toBeNull());
    expect(ultimo(t)).toMatchObject({ method: 'confirmar', corpo: { form: { name: 'pergunta', data: { motivo: 'mudou' } } } });
  });

  it('expandable recolhe o formulário, envia os campos e abre sozinho no erro', async () => {
    const t = abrir(pagina([construtor([{ slots: [rotulo('Nome'), [no('TEntry', { name: 'nome', value: 'Ana' })]] }], {
      title: 'Filtros', expandable: { label: 'Filtrar', icon: 'fas:filter', start_hidden: true },
      header_actions: [no('TButton', { label: 'Buscar', action: { class: 'X', method: 'buscar', post: true, static: true } })],
    })]), comErros({ form: 'f', fields: { nome: ['Nome curto'] } }));
    const alternar = await screen.findByRole('button', { name: 'Filtrar' });
    const campo = screen.getByLabelText('Nome');
    expect(alternar).toHaveAttribute('aria-expanded', 'false');
    expect(campo).not.toBeVisible();
    await t.usuario.click(screen.getByRole('button', { name: 'Buscar' }));
    await waitFor(() => expect(campo).toBeVisible());
    expect(ultimo(t).corpo.form!.data).toEqual({ nome: 'Ana' });
    await waitFor(() => expect(campo).toHaveFocus()); // o foco vem logo depois de aparecer
    await t.usuario.click(alternar);
    expect(campo).not.toBeVisible();
  });
});

describe('peças da página', () => {
  it('grid_row inclui, troca e tira linha; height deixa o título fixo', async () => {
    const linha = (id: number, nome: string) => ({ id, cells: { nome } });
    const grade = { ...no('TDataGrid', { height: 200, columns: [{ name: 'nome', label: 'Nome' }], rows: [linha(1, 'Ana'), linha(2, 'Bia')] }), id: 'grade' };
    const t = await mostrar([grade],
      [{ command: 'grid_row', grid: 'grade', op: 'append', row: linha(3, 'Caio') }, { command: 'grid_row', grid: 'grade', op: 'replace', id: '1', row: linha(1, 'Ana Maria') }, { command: 'grid_row', grid: 'grade', op: 'remove', id: 2 }]);
    const caixa = document.getElementById('grade')!;
    expect(caixa).toHaveStyle({ maxHeight: '200px' });
    expect(caixa).toHaveClass('altura-fixa');
    await t.rodar();
    await waitFor(() => expect(screen.getAllByRole('cell').map((c) => c.textContent)).toEqual(['Ana Maria', 'Caio']));
  });

  it('TAlert avisa e fecha', async () => {
    const t = await mostrar([no('TAlert', { kind: 'danger', closable: true }, ['Fatura ', el('b', ['vencida'])]), no('TAlert', { kind: 'info' }, ['Só leitura'])]);
    expect(screen.getByRole('alert')).toHaveTextContent('Fatura vencida');
    expect(screen.getByText('Só leitura').closest('[role="status"]')).toHaveClass('info');
    await t.usuario.click(screen.getByRole('button', { name: 'Fechar aviso' }));
    expect(screen.queryByRole('alert')).toBeNull();
  });

  it('TNotebook em pílulas, ao lado, troca com as setas para cima e para baixo', async () => {
    const t = await mostrar([no('TNotebook', { pills: true, direction: 'left', divisions: [3, 9], pages: [{ title: 'Dados', children: ['um'] }, { title: 'Pacote', children: ['dois'] }] })]);
    const abas = screen.getByRole('tablist');
    expect(abas).toHaveAttribute('aria-orientation', 'vertical');
    expect(abas).toHaveClass('em-pilulas');
    expect(abas.parentElement!.style.getPropertyValue('--colunas')).toBe('minmax(0, 3fr) minmax(0, 9fr)');
    await t.usuario.click(screen.getByRole('tab', { name: 'Dados' }));
    fireEvent.keyDown(screen.getByRole('tab', { name: 'Dados' }), { key: 'ArrowDown' });
    expect(screen.getByRole('tab', { name: 'Pacote' })).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByText('dois')).toBeVisible();
  });

  it('TAccordion começa fechado, e cada painel abre sem fechar os outros', async () => {
    const t = await mostrar([no('TAccordion', { pages: [{ title: 'Prazo', children: ['três dias'] }, { title: 'Troca', children: ['um mês'] }] })]);
    const [prazo, troca] = [screen.getByRole('button', { name: 'Prazo' }), screen.getByRole('button', { name: 'Troca' })];
    expect(prazo).toHaveAttribute('aria-expanded', 'false');
    expect(screen.getByText('três dias')).not.toBeVisible();
    await t.usuario.click(prazo);
    await t.usuario.click(troca);
    expect(screen.getByRole('region', { name: 'Prazo' })).toBeVisible();
    expect(screen.getByText('um mês')).toBeVisible();
    await t.usuario.click(prazo);
    expect(screen.getByText('três dias')).not.toBeVisible();
    expect(screen.getByText('um mês')).toBeVisible();
  });
});
