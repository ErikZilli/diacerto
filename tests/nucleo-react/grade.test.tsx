import { screen, waitFor } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { abrir, no, pagina, soComandos } from './apoio.tsx';

const colunas = [{ name: 'nome', label: 'Nome', searchable: true }, { name: 'valor', label: 'Valor', align: 'right' }];
const visiveis = () => screen.getAllByRole('row').map((r) => r.textContent).filter((t) => /na|Bia/.test(t ?? ''));

describe('datagrid completo', () => {
  it('edita na célula: Enter grava, Esc desiste e a célula espera o servidor', async () => {
    const editar = { class: 'X', method: 'on_inline_edit', params: { key: 1 }, static: true };
    const { pedidos, usuario } = abrir(pagina([no('TDataGrid', { columns: colunas, rows: [{ id: 1, cells: { nome: 'Ana', valor: 'R$ 5,00' }, edits: { valor: { value: '5,00', action: editar } } }] })]), soComandos());
    await usuario.click(await screen.findByRole('button', { name: 'Editar Valor: R$ 5,00' }));
    await usuario.keyboard('9{Escape}');
    expect(pedidos).toHaveLength(1);
    await usuario.click(screen.getByRole('button', { name: 'Editar Valor: R$ 5,00' }));
    const campo = screen.getByRole('textbox', { name: 'Valor' });
    expect(campo).toHaveValue('5,00');
    await usuario.clear(campo);
    await usuario.type(campo, '7,00{Enter}');
    await waitFor(() => expect(pedidos).toHaveLength(2));
    expect(pedidos[1]).toMatchObject({ method: 'on_inline_edit', corpo: { params: { key: 1, field: 'valor', value: '7,00' } } });
    expect(screen.getByRole('button', { name: 'Editar Valor: R$ 5,00' })).toBeVisible();
  });

  it('grupos, subtotais e popover', async () => {
    const { usuario } = abrir(pagina([no('TDataGrid', { columns: colunas, rows: [
      { kind: 'group', level: 0, label: 'Pacote: Completo' },
      { id: 1, cells: { nome: 'Ana', valor: '5' }, popover: { title: 'Detalhe', content: ['Desde 2024'] } },
      { kind: 'subtotal', level: 0, cells: { valor: 'R$ 5,00' } },
    ] })]));
    expect(await screen.findByRole('rowheader', { name: 'Pacote: Completo' })).toHaveAttribute('colspan', '2');
    expect(screen.getByRole('row', { name: /R\$ 5,00/ })).toHaveClass('subtotal');
    await usuario.hover(screen.getByRole('row', { name: /Ana/ }));
    expect(await screen.findByRole('tooltip')).toHaveTextContent('DetalheDesde 2024');
    await usuario.unhover(screen.getByRole('row', { name: /Ana/ }));
    expect(screen.queryByRole('tooltip')).toBeNull();
  });

  it('clicar no grupo recolhe as linhas dele e deixa o subtotal', async () => {
    const grupo = (level: number, label: string) => ({ kind: 'group', level, label });
    const { usuario } = abrir(pagina([no('TDataGrid', { columns: colunas, rows: [
      grupo(0, 'Um'), grupo(1, 'Um.A'), { id: 1, cells: { nome: 'Ana', valor: '5' } }, { kind: 'subtotal', level: 1, cells: { valor: 'sub A' } }, { kind: 'subtotal', level: 0, cells: { valor: 'sub Um' } },
      grupo(0, 'Dois'), { id: 2, cells: { nome: 'Bia', valor: '7' } },
    ] })]));
    const um = await screen.findByRole('button', { name: 'Um' });
    await usuario.click(um);
    expect(um).toHaveAttribute('aria-expanded', 'false');
    for (const some of ['Um.A', 'Ana', 'sub A']) expect(screen.queryByText(some)).toBeNull();
    for (const fica of ['sub Um', 'Dois', 'Bia']) expect(screen.getByText(fica)).toBeVisible();
    await usuario.click(um);
    expect(screen.getByText('Ana')).toBeVisible();
  });

  it('busca na coluna e busca rápida filtram na tela', async () => {
    const rows = [{ id: 1, cells: { nome: no('TElement', { tag: 'b' }, ['Ána']), valor: 1 }, search_text: 'ana vip' }, { id: 2, cells: { nome: 'Bia', valor: 2 }, search_text: 'bia' }];
    const { pedidos, usuario } = abrir(pagina([no('TEntry', { name: 'busca', label: 'Busca' }), no('TDataGrid', { columns: colunas, rows, search_input: 'busca' })]));
    await usuario.type(await screen.findByRole('searchbox', { name: 'Buscar em Nome' }), 'ana');
    expect(visiveis()).toHaveLength(1);
    await usuario.clear(screen.getByRole('searchbox', { name: 'Buscar em Nome' }));
    expect(visiveis()).toHaveLength(2);
    await usuario.type(screen.getByRole('textbox', { name: 'Busca' }), 'BIA');
    expect(visiveis()).toEqual([expect.stringContaining('Bia')]);
    await usuario.type(screen.getByRole('textbox', { name: 'Busca' }), 'zzz');
    expect(screen.getByText(/Nenhum registro/)).toBeVisible();
    expect(pedidos).toHaveLength(1);
  });

  it('grupo de ações abre um menu', async () => {
    const ver = { class: 'X', method: 'on_view', params: { id: 1 } };
    const { pedidos, usuario } = abrir(pagina([no('TDataGrid', { columns: colunas, rows: [{ id: 1, cells: { nome: 'Ana' }, actions: [[null, ver, null, null]] }],
      actions: [{ kind: 'group', label: 'Ações', items: [{ header: 'Registro' }, { label: 'Ver' }, { separator: true }, { label: 'Excluir' }] }] })]));
    await usuario.click(await screen.findByRole('button', { name: 'Ações' }));
    expect(screen.getByText('Registro')).toBeVisible();
    expect(screen.queryByRole('button', { name: 'Excluir' })).toBeNull();
    await usuario.click(screen.getByRole('button', { name: 'Ver' }));
    await waitFor(() => expect(pedidos[1]).toMatchObject({ method: 'on_view' }));
  });
});

describe('recipientes e menu da F3', () => {
  it('TExpander, TFrame, TPanel, TScroll, TTable e TPageFrame', async () => {
    const { usuario, container } = abrir(pagina([
      no('TExpander', { label: 'Mais' }, ['escondido']), no('TFrame', { legend: 'Endereço' }, ['rua']),
      no('TPanel', { width: 200, height: 100, items: [{ col: 10, row: 20, children: ['solto'] }] }), no('TScroll', { height: 50 }, ['rolagem']),
      no('TTable', { border: 1 }, [
        no('TTableRow', { section: 'thead' }, [no('TTableCell', { tag: 'th', colspan: 2 }, ['Título'])]), no('TTableRow', {}, [no('TTableCell', {}, ['a']), no('TTableCell', { align: 'right' }, ['b'])]),
      ]),
      no('TPageFrame', { class: 'Outra', method: 'on_view', params: { id: 1 } }),
    ]));
    await screen.findByRole('button', { name: 'Mais' });
    expect(screen.getByText('escondido')).not.toBeVisible();
    await usuario.click(screen.getByRole('button', { name: 'Mais' }));
    expect(screen.getByText('escondido')).toBeVisible();
    await usuario.keyboard('{Escape}');
    expect(screen.getByText('escondido')).not.toBeVisible();
    expect(screen.getByRole('group', { name: 'Endereço' })).toHaveTextContent('rua');
    expect(screen.getByRole('columnheader', { name: 'Título' })).toHaveAttribute('colspan', '2');
    expect(container.querySelector('iframe')).toHaveAttribute('src', '/?class=Outra&method=on_view&id=1');
  });

  it('TMenuBar abre submenu e chama a ação', async () => {
    const { pedidos, usuario } = abrir(pagina([no('TMenuBar', { items: [
      no('TMenuItem', { label: 'Relatórios', items: [no('TMenuItem', { label: 'Vendas', action: { class: 'Vendas' } })] }), no('TMenuItem', { label: 'Site', url: 'https://x.com' }),
    ] })]));
    await usuario.click(await screen.findByRole('button', { name: 'Relatórios' }));
    expect(screen.getByRole('link', { name: 'Site' })).toHaveAttribute('rel', 'noopener noreferrer');
    await usuario.click(screen.getByRole('link', { name: 'Vendas' }));
    await waitFor(() => expect(pedidos[1]).toMatchObject({ class: 'Vendas' }));
  });
});
