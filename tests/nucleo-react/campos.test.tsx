import { fireEvent, screen, waitFor, within } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import type { No, Resposta } from '../../lib/nucleo-react/engine/contrato.ts';
import { abrir, no, pagina, soComandos } from './apoio.tsx';

const linha = (rotulo: string, campo: No) => ({ kind: 'fields', slots: [[no('TLabel', { value: rotulo })], [campo]] });
const form = (...linhas: [string, No][]) => no('BootstrapFormBuilder', {
  name: 'f', title: 'F', pages: [{ title: null, rows: linhas.map(([r, c]) => linha(r, c)) }],
  actions: [no('TButton', { label: 'Salvar', action: { class: 'F', method: 'on_save', post: true } })],
});
const itens = [['1', 'Um'], ['2', 'Dois'], ['3', 'Três']];

/** Abre com os campos, faz o que o teste pedir, salva e devolve o que foi enviado. */
async function enviar(campos: [string, No][], agir?: (t: ReturnType<typeof abrir>) => Promise<void>, ...respostas: Resposta[]) {
  const t = abrir(pagina([form(...campos)]), ...respostas, soComandos());
  await screen.findByRole('button', { name: 'Salvar' });
  await agir?.(t);
  await t.usuario.click(screen.getByRole('button', { name: 'Salvar' }));
  await waitFor(() => expect(t.pedidos.at(-1)?.method).toBe('on_save'));
  return t.pedidos.at(-1)!.corpo.form!.data;
}

describe('campos de escolha', () => {
  it('TCheckButton manda o index_value ou vazio', async () => {
    const dados = await enviar([
      ['Ativo', no('TCheckButton', { name: 'a', index_value: '1', value: 1 })], ['Novo', no('TCheckButton', { name: 'b', index_value: 'S', use_switch: true })],
    ], async ({ usuario }) => {
      await usuario.click(screen.getByRole('checkbox', { name: 'Ativo' }));
      await usuario.click(screen.getByRole('switch', { name: 'Novo' }));
    });
    expect(dados).toEqual({ a: '', b: 'S' });
  });

  it('TCheckGroup marca, marca todos e obedece check_none', async () => {
    const dados = await enviar([['Dias', no('TCheckGroup', { name: 'd', items: itens, value: ['2'], check_all: true })]], async ({ usuario }) => {
      const grupo = screen.getByRole('group', { name: 'Dias' });
      expect(within(grupo).getByRole('checkbox', { name: 'Dois' })).toBeChecked();
      await usuario.click(within(grupo).getByRole('checkbox', { name: 'Marcar todos' }));
      await usuario.click(within(grupo).getByRole('checkbox', { name: 'Um' }));
    });
    expect(dados).toEqual({ d: ['2', '3'] });
  });

  it('TRadioGroup', async () => {
    expect(await enviar([['Tipo', no('TRadioGroup', { name: 't', items: itens, value: 1, use_button: true })]], async ({ usuario }) => {
      expect(screen.getByRole('radio', { name: 'Um' })).toBeChecked();
      await usuario.click(within(screen.getByRole('radiogroup', { name: 'Tipo' })).getByRole('radio', { name: 'Três' }));
    })).toEqual({ t: '3' });
  });

  it('TSelect múltiplo e simples', async () => {
    expect(await enviar([
      ['Vários', no('TSelect', { name: 'v', items: itens, value: ['1'] })], ['Só um', no('TSelect', { name: 's', items: itens, multiple: false, value: '2' })],
    ], async ({ usuario }) => { await usuario.selectOptions(screen.getByRole('listbox', { name: 'Vários' }), ['3']); })).toEqual({ v: ['1', '3'], s: '2' });
  });

  it('TCombo com busca filtra sem acento e escolhe pelo teclado', async () => {
    expect(await enviar([['Número', no('TCombo', { name: 'n', items: itens, search: true, value: '1' })]], async ({ usuario }) => {
      const combo = screen.getByRole('combobox', { name: 'Número' });
      expect(combo).toHaveValue('Um');
      await usuario.click(combo);
      expect(screen.getAllByRole('option')).toHaveLength(3);
      await usuario.keyboard('tres');
      expect(screen.getAllByRole('option').map((o) => o.textContent)).toEqual(['Três']);
      await usuario.keyboard('{Enter}');
      expect(combo).toHaveValue('Três');
      expect(screen.queryByRole('listbox')).toBeNull();
    })).toEqual({ n: '3' });
  });

  it('TMultiCombo e TMultiEntry montam listas, com remoção', async () => {
    expect(await enviar([
      ['Cores', no('TMultiCombo', { name: 'c', items: itens, value: ['1'] })], ['Tags', no('TMultiEntry', { name: 't', max_size: 2 })],
    ], async ({ usuario }) => {
      await usuario.click(screen.getByRole('combobox', { name: 'Cores' }));
      await usuario.click(screen.getByRole('option', { name: 'Dois' }));
      await usuario.click(screen.getByRole('button', { name: 'Tirar Um' }));
      await usuario.type(screen.getByRole('combobox', { name: 'Tags' }), 'azul{Enter}verde{Enter}rosa{Enter}');
    })).toEqual({ c: ['2'], t: ['azul', 'verde'] });
  });

  it('TUniqueSearch busca no servidor e mostra o rótulo', async () => {
    const achados: Resposta = { ...soComandos(), data: [['9', 'Marina Couto']] };
    const servico = { class: 'MultiSearch', method: 'on_search', params: { signed: 'h' }, static: true };
    const t = { pedidos: [] as unknown[] };
    expect(await enviar([['Cliente', no('TUniqueSearch', { name: 'c', service: servico, min_length: 2, items: [['7', 'Ana']], value: '7' })]], async ({ usuario, pedidos }) => {
      const campo = screen.getByRole('combobox', { name: 'Cliente' });
      expect(campo).toHaveValue('Ana');
      await usuario.clear(campo);
      await usuario.type(campo, 'mar');
      await usuario.click(await screen.findByRole('option', { name: 'Marina Couto' }));
      expect(campo).toHaveValue('Marina Couto');
      t.pedidos = [...pedidos];
    }, achados)).toEqual({ c: '9' });
    expect(t.pedidos).toHaveLength(2);
    expect(t.pedidos[1]).toMatchObject({ class: 'MultiSearch', static: '1', corpo: { params: { signed: 'h', value: 'mar' }, form: null } });
  });
});

describe('campos de texto e número', () => {
  it('TNumeric, TSpinner, TSlider, TText, TTime, TDateTime e TColor', async () => {
    expect(await enviar([
      ['Valor', no('TNumeric', { name: 'v', value: '1234.5', numeric_mask: { decimals: 2, decimal_separator: ',', thousand_separator: '.' } })],
      ['Qtd', no('TSpinner', { name: 'q', min: 0, max: 3, step: 2, value: 1 })],
      ['Volume', no('TSlider', { name: 's', min: 0, max: 10, value: 4 })],
      ['Obs', no('TText', { name: 'o', max_length: 5 })],
      ['Hora', no('TTime', { name: 'h', value: '09:00:00' })],
      ['Início', no('TDateTime', { name: 'i', value: '2026-12-22T14:30:00' })],
      ['Cor', no('TColor', { name: 'c', value: '#2b6cd0' })],
    ], async ({ usuario }) => {
      await usuario.click(screen.getByRole('button', { name: 'Aumentar' }));
      expect(screen.getByRole('button', { name: 'Aumentar' })).toBeDisabled();
      fireEvent.change(screen.getByRole('slider', { name: 'Volume' }), { target: { value: '8' } });
      await usuario.type(screen.getByRole('textbox', { name: 'Obs' }), 'abcdefg');
      await usuario.clear(screen.getByRole('textbox', { name: 'Hora' }));
      await usuario.type(screen.getByRole('textbox', { name: 'Hora' }), '1015');
    })).toEqual({ v: '1.234,50', q: '3', s: '8', o: 'abcde', h: '10:15', i: '22/12/2026 14:30', c: '#2b6cd0' });
  });

  it('exit_on_enter sai do campo e não envia o formulário', async () => {
    const { pedidos, usuario } = abrir(pagina([form(['Código', no('TEntry', { name: 'c', exit_on_enter: true, exit_action: { class: 'F', method: 'on_exit', static: true, post: true } })])]), soComandos());
    const campo = await screen.findByRole('textbox', { name: 'Código' });
    await usuario.type(campo, '12{Enter}');
    expect(campo).not.toHaveFocus();
    await waitFor(() => expect(pedidos.map((p) => p.method)).toEqual([null, 'on_exit']));
    expect(pedidos[1]!.corpo.params).toMatchObject({ _field_name: 'c' });
  });

  it('insert_content escreve na posição do cursor', async () => {
    const sair = { class: 'F', method: 'on_exit', static: true };
    expect(await enviar([['Texto', no('TText', { name: 't', value: 'Oi !', exit_action: sair })]], async ({ usuario }) => {
      const area = screen.getByRole<HTMLTextAreaElement>('textbox', { name: 'Texto' });
      area.focus();
      area.setSelectionRange(3, 3);
      await usuario.tab();
      await waitFor(() => expect(area).toHaveValue('Oi Ana!'));
    }, soComandos({ command: 'insert_content', form: 'f', field: 't', content: 'Ana' }))).toEqual({ t: 'Oi Ana!' });
  });
});

describe('ícone e separador', () => {
  it('TIcon busca pelo nome em português e TFormSeparator é título', async () => {
    expect(await enviar([['Ícone', no('TIcon', { name: 'i' })], ['', no('TFormSeparator', { text: 'Endereço' })]], async ({ usuario }) => {
      expect(screen.getByRole('heading', { name: 'Endereço' })).toBeVisible();
      await usuario.type(screen.getByRole('combobox', { name: 'Ícone' }), 'barbearia');
      await usuario.keyboard('{Enter}');
    })).toEqual({ i: 'fas:scissors' });
  });
});

describe('listas e arquivos', () => {
  it('TSortList reordena e move entre listas conectadas', async () => {
    expect(await enviar([
      ['Livres', no('TSortList', { name: 'a', items: itens, connected_to: ['b'] })], ['Escolhidos', no('TSortList', { name: 'b', items: [], connected_to: ['a'], limit: 1 })],
    ], async ({ usuario }) => {
      await usuario.click(screen.getByRole('button', { name: 'Descer Um' }));
      await usuario.click(screen.getByRole('button', { name: 'Mover Três para Escolhidos' }));
      expect(screen.getByRole('button', { name: 'Mover Dois para Escolhidos' })).toBeDisabled();
    })).toEqual({ a: ['2', '1'], b: ['3'] });
  });

  it('TCheckList marca linhas e todas', async () => {
    const lista = no('TCheckList', { name: 'g', columns: [{ name: 'nome', label: 'Nome' }], rows: itens.map(([id, nome]) => ({ id, cells: { nome } })), value: ['1'] });
    expect(await enviar([['Grupos', lista]], async ({ usuario }) => {
      expect(screen.getByRole('checkbox', { name: 'Um' })).toBeChecked();
      await usuario.click(screen.getByRole('checkbox', { name: 'Marcar todos' }));
      await usuario.click(screen.getByRole('checkbox', { name: 'Dois' }));
    })).toEqual({ g: ['1', '3'] });
  });

  it('TArrowStep troca a etapa e chama a ação', async () => {
    const { pedidos, usuario } = abrir(pagina([form(['Etapa', no('TArrowStep', { name: 'e', items: itens, value: '1', action: { class: 'F', method: 'on_etapa', static: true, post: true } })])]), soComandos());
    await usuario.click(await screen.findByRole('button', { name: 'Dois' }));
    await waitFor(() => expect(pedidos[1]?.corpo).toMatchObject({ params: { key: '2', value: 'Dois' }, form: { data: { e: '2' } } }));
    expect(screen.getByRole('button', { name: 'Dois' })).toHaveAttribute('aria-current', 'step');
  });

  it('TFile envia, mostra e tira; extensão errada nem sai do navegador', async () => {
    const enviado: Resposta = { ...soComandos(), data: { file_name: 'a.pdf', upload_id: 'u1' } };
    expect(await enviar([
      ['Contrato', no('TFile', { name: 'c', extensions: ['pdf'], service: { class: 'Up' } })], ['Foto', no('TFile', { name: 'f', value: { file_id: 'f1', file_name: 'eu.png' } })],
      ['Anexos', no('TMultiFile', { name: 'm', value: [{ file_id: 'a1', file_name: 'x.txt', url: '/x' }, { file_id: 'a2', file_name: 'x.txt', url: 'https://fora.com/x' }] })],
    ], async ({ usuario, envios }) => {
      expect(screen.getAllByRole('link', { name: 'x.txt' })).toHaveLength(1);
      const campo = screen.getByLabelText('Contrato');
      fireEvent.change(campo, { target: { files: [new File(['x'], 'v.exe')] } });
      expect(await screen.findByText(/Só aceita: pdf/)).toBeVisible();
      expect(envios).toHaveLength(0);
      fireEvent.change(campo, { target: { files: [new File(['x'], 'a.pdf')] } });
      expect(await screen.findByText('a.pdf')).toBeVisible();
      expect(envios[0]!.url).toBe('/engine/upload?class=Up');
      expect(envios[0]!.corpo.get('name')).toBe('c');
      await usuario.click(screen.getByRole('button', { name: 'Tirar eu.png' }));
    }, enviado)).toEqual({ c: { file_name: 'a.pdf', upload_id: 'u1' }, f: null, m: [{ file_id: 'a1', file_name: 'x.txt' }, { file_id: 'a2', file_name: 'x.txt' }] });
  });

  it('TFieldList: linhas, soma, erro na linha e resposta para uma linha', async () => {
    const mascara = { decimals: 2, decimal_separator: ',', thousand_separator: '.' };
    const lista = no('TFieldList', {
      name: 'itens', sortable: true, removable: true, clonable: true,
      fields: [
        { label: 'Produto', field: no('TEntry', { name: 'produto', exit_action: { class: 'F', method: 'on_produto', static: true } }) },
        { label: 'Valor', sum: true, field: no('TNumeric', { name: 'valor', numeric_mask: mascara }) }, { field: no('THidden', { name: 'id' }) },
      ],
      rows: [{ id: 5, produto: 'Tapete', valor: '99.90' }, { id: 6, produto: 'Bola', valor: '10' }],
    });
    const { pedidos, usuario } = abrir(pagina([form(['Itens', lista])]), soComandos(),
      { ...soComandos(), errors: { form: 'f', fields: { 'itens.1.valor': ['Valor inválido'] } } }, soComandos());
    await waitFor(() => expect(screen.getAllByRole('textbox', { name: 'Produto' })).toHaveLength(2));
    expect(screen.getByText('109,90')).toBeVisible();
    await usuario.click(screen.getByRole('button', { name: 'Adicionar linha' }));
    await usuario.type(screen.getAllByRole('textbox', { name: 'Produto' })[2]!, 'Faixa');
    await usuario.type(screen.getAllByRole('textbox', { name: 'Valor' })[2]!, '500');
    expect(screen.getByText('114,90')).toBeVisible();
    await waitFor(() => expect(pedidos[1]!.corpo.params).toMatchObject({ _field_name: 'produto', _row_index: 2, _row_data: { produto: 'Faixa' } }));
    await usuario.click(screen.getAllByRole('button', { name: 'Tirar linha' })[0]!);
    await usuario.click(screen.getAllByRole('button', { name: 'Subir linha' })[1]!);
    await usuario.click(screen.getByRole('button', { name: 'Salvar' }));
    await waitFor(() => expect(pedidos[2]!.corpo.form!.data).toEqual({ itens: [{ produto: 'Faixa', valor: '5,00', id: '' }, { produto: 'Bola', valor: '10,00', id: '6' }] }));
    await waitFor(() => expect(screen.getAllByRole('textbox', { name: 'Valor' })[1]).toHaveAccessibleDescription('Valor inválido'));
  });

  it('send_data troca as linhas da lista e alcança uma linha só', async () => {
    const lista = no('TFieldList', { name: 'l', fields: [{ label: 'A', field: no('TEntry', { name: 'a' }) }], rows: [{ a: '1' }] });
    const { usuario } = abrir(pagina([form(['L', lista])]), soComandos({ command: 'send_data', form: 'f', data: { l: [{ a: 'x' }, { a: 'y' }] } }));
    await usuario.click(await screen.findByRole('button', { name: 'Salvar' }));
    await waitFor(() => expect(screen.getAllByRole('textbox', { name: 'A' }).map((c) => (c as HTMLInputElement).value)).toEqual(['x', 'y']));
  });
});

describe('janela e seek', () => {
  it('open_window abre por cima, os comandos seguintes esperam o desenho, e reload não repete a gravação', async () => {
    const janela = pagina([no('TForm', { name: 'j' }, [no('TEntry', { name: 'x', label: 'X' }), no('TButton', { label: 'Gravar', action: { class: 'Cor', method: 'on_save', post: true } })])], { class: 'Cor', title: 'Cor', target: 'window' });
    const { pedidos, usuario } = abrir(pagina([no('TButton', { label: 'Abrir', action: { class: 'T', method: 'on_abrir', static: true } })]),
      soComandos({ command: 'open_window', page: janela.page! }, { command: 'send_data', form: 'j', data: { x: '7' } }), { ...janela, commands: [{ command: 'reload' }] }, janela);
    await usuario.click(await screen.findByRole('button', { name: 'Abrir' }));
    const caixa = await screen.findByRole('dialog', { name: 'Cor' });
    await waitFor(() => expect(within(caixa).getByRole('textbox', { name: 'X' })).toHaveValue('7'));
    expect(screen.getByRole('button', { name: 'Abrir' })).toBeInTheDocument();
    await usuario.click(within(caixa).getByRole('button', { name: 'Gravar' }));
    await waitFor(() => expect(pedidos).toHaveLength(4));
    expect(pedidos[3]).toMatchObject({ class: 'Cor', method: null, corpo: { form: null } });
  });

  it('TSeekButton abre a janela, recebe o valor e fecha', async () => {
    const seek = no('TSeekButton', { name: 'pacote', action: { class: 'PacoteSeek', params: { _field_name: 'pacote' } }, auxiliar: no('TEntry', { name: 'pacote_nome', label: 'Nome do pacote', editable: false }) });
    const janela = pagina([no('TButton', { label: 'Escolher', action: { class: 'PacoteSeek', method: 'on_select', static: true } })], { class: 'PacoteSeek', title: 'Escolher pacote', target: 'window' });
    expect(await enviar([['Pacote', seek]], async ({ usuario }) => {
      await usuario.click(screen.getByRole('button', { name: 'Procurar' }));
      const caixa = await screen.findByRole('dialog', { name: 'Escolher pacote' });
      expect(location.search).toBe('');
      await usuario.click(within(caixa).getByRole('button', { name: 'Escolher' }));
      await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull());
      expect(screen.getByRole('textbox', { name: 'Pacote' })).toHaveValue('2');
    }, janela, soComandos({ command: 'send_data', form: 'f', data: { pacote: '2', pacote_nome: 'Completo' } }, { command: 'close_window' }))).toEqual({ pacote: '2', pacote_nome: 'Completo' });
  });
});
