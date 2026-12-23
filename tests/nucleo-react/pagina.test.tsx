import { screen, waitFor, within } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { registrarFuncao } from '../../lib/nucleo-react/engine/funcoes.ts';
import { casca, abrir, no, pagina, soComandos } from './apoio.tsx';

const botao = (label: string, method = 'on_x', action = {}) => no('TButton', { label, action: { class: 'Tela', method, ...action } });

describe('datagrid', () => {
  const grade = no('BootstrapDatagridWrapper', {
    columns: [
      { name: 'id', label: 'Id', align: 'center', sorted: 'desc', action: { class: 'Tela', method: 'on_reload', params: { order: 'id', direction: 'asc' } } },
      { name: 'nome', label: 'Nome', align: 'left' },
      { name: 'status', label: 'Status', align: 'center' },
      { name: 'oculta', label: 'Oculta', visible: false },
    ],
    actions: [{ label: 'Editar', icon: 'far:edit blue' }, { label: 'Excluir', icon: 'far:trash-alt red' }],
    rows: [
      { id: '2', cells: { id: 2, nome: '<b>Bia</b>', status: no('TElement', { tag: 'span', attributes: { class: 'label label-success' } }, ['Ativo']) },
        actions: [{ class: 'Form', method: 'on_edit', params: { id: 2 } }, null] },
    ],
  });
  it('desenha células como texto, ações por linha e ordenação', async () => {
    const { pedidos, usuario } = abrir(pagina([grade]));
    const linha = await screen.findByRole('row', { name: /Bia/ });
    expect(within(linha).getByText('<b>Bia</b>')).toBeVisible();
    expect(within(linha).getByText('Ativo')).toHaveClass('label-success');
    expect(within(linha).queryByRole('button', { name: 'Excluir' })).toBeNull();
    expect(screen.queryByText('Oculta')).toBeNull();
    expect(screen.getByRole('columnheader', { name: 'Id' })).toHaveAttribute('aria-sort', 'descending');
    await usuario.click(screen.getByRole('button', { name: 'Id' }));
    await waitFor(() => expect(pedidos[1]?.corpo).toMatchObject({ params: { order: 'id', direction: 'asc' }, form: null }));
    await usuario.click(await screen.findByRole('button', { name: 'Editar' }));
    await waitFor(() => expect(pedidos[2]).toMatchObject({ class: 'Form', corpo: { params: { id: 2 } } }));
    expect(location.search).toBe('?class=Form&method=on_edit&id=2');
  });
  it('sem linhas mostra o aviso', async () => {
    abrir(pagina([no('TDataGrid', { columns: [{ name: 'a', label: 'A' }], rows: [] })]));
    expect(await screen.findByText(/Nenhum registro encontrado/)).toBeVisible();
  });
});

describe('paginação', () => {
  it('manda offset, limite e ordem', async () => {
    const { pedidos, usuario } = abrir(pagina([no('TPageNavigation', {
      count: 603, limit: 10, page: 1, order: 'id', direction: 'desc', limits: [10, 20], action: { class: 'Tela', method: 'on_reload' },
    })]));
    expect(await screen.findByText('1 a 10 de 603 registros')).toBeVisible();
    expect(screen.getByRole('button', { name: 'Página anterior' })).toBeDisabled();
    await usuario.click(screen.getByRole('button', { name: 'Página 3' }));
    await waitFor(() => expect(pedidos[1]?.corpo.params).toEqual({ offset: 20, limit: 10, page: 3, first_page: 1, order: 'id', direction: 'desc' }));
    await usuario.selectOptions(await screen.findByRole('combobox', { name: 'por página' }), '20');
    await waitFor(() => expect(pedidos[2]?.corpo.params).toMatchObject({ limit: 20, page: 1, offset: 0 }));
  });
});

describe('recipientes', () => {
  it('abas, painel e tipo desconhecido', async () => {
    const { usuario } = abrir(pagina([
      no('TPanelGroup', { title: 'Painel', footer: [no('TLabel', { value: 'Rodapé' })], collapsible: true }, [no('TLabel', { value: 'Corpo' })]),
      no('TNotebook', { pages: [{ title: 'Um', children: ['texto um'] }, { title: 'Dois', children: ['texto dois'] }] }),
      no('TInventado'),
    ]));
    await usuario.click(await screen.findByRole('button', { name: 'Painel' }));
    expect(screen.getByText('Corpo')).not.toBeVisible();
    expect(screen.getByText('texto dois')).not.toBeVisible();
    screen.getByRole('tab', { name: 'Um' }).focus();
    await usuario.keyboard('{ArrowRight}');
    expect(screen.getByRole('tab', { name: 'Dois' })).toHaveFocus();
    expect(screen.getByText('texto dois')).toBeVisible();
    expect(screen.getByText(/TInventado/)).toBeVisible();
  });
  it('rodapé com atalhos, e lista com link de fora', async () => {
    const t = abrir(pagina([no('TDropDown', { label: 'Ajuda', items: [{ kind: 'action', label: 'Site', url: 'https://exemplo.com.br' }, { kind: 'action', label: 'Ruim', url: 'javascript:alert(1)' }] })]));
    await t.usuario.click(await screen.findByRole('button', { name: 'Ajuda' }));
    expect(screen.getByRole('link', { name: 'Site' })).toHaveAttribute('rel', 'noopener noreferrer');
    expect(screen.queryByRole('link', { name: 'Ruim' })).toBeNull();
    await t.usuario.click(screen.getByRole('link', { name: 'Manuais' }));
    expect(t.pedidos.at(-1)!.class).toBe('WikiList');
  });
  it('TElement descarta marcação perigosa', async () => {
    const { container } = abrir(pagina([
      no('TElement', { tag: 'a', attributes: { href: 'javascript:alert(1)', onclick: 'x()', title: 'ok', style: 'x' } }, ['link']),
      no('TElement', { tag: 'script' }, ['alert(1)']),
    ]));
    const link = await screen.findByText('link');
    expect(link.getAttributeNames()).toEqual(['title']);
    expect(container.querySelector('script')).toBeNull();
  });
  it('link de outro site abre em outra aba e não conta de onde veio', async () => {
    abrir(pagina([
      no('TElement', { tag: 'a', attributes: { href: 'https://fora.com/x.png' } }, ['fora']),
      no('TElement', { tag: 'a', attributes: { href: '/engine/download?signed=x' } }, ['daqui']),
    ]));
    expect(await screen.findByText('fora')).toHaveAttribute('rel', 'noopener noreferrer');
    expect(screen.getByText('fora')).toHaveAttribute('target', '_blank');
    expect(screen.getByText('daqui')).not.toHaveAttribute('target');
  });
});

describe('comandos', () => {
  it('pergunta chama a ação do sim e a do não fecha', async () => {
    const pergunta = soComandos({ command: 'question', text: 'Excluir?', action_yes: { class: 'Tela', method: 'delete', params: { id: 1 }, static: true } });
    const { pedidos, usuario } = abrir(pagina([botao('Apagar')]), pergunta, pergunta, soComandos({ command: 'toast', kind: 'success', text: 'Excluído' }));
    await usuario.click(await screen.findByRole('button', { name: 'Apagar' }));
    await usuario.click(within(await screen.findByRole('dialog', { name: 'Pergunta' })).getByRole('button', { name: 'Não' }));
    expect(screen.queryByRole('dialog')).toBeNull();
    await usuario.click(screen.getByRole('button', { name: 'Apagar' }));
    await usuario.click(await screen.findByRole('button', { name: 'Sim' }));
    expect(await screen.findByText('Excluído')).toBeVisible();
    expect(pedidos.map((p) => p.method)).toEqual([null, 'on_x', 'on_x', 'delete']);
  });

  it('enfileira mensagens e só navega depois delas', async () => {
    const { pedidos, usuario } = abrir(pagina([botao('Ir')]), soComandos(
      { command: 'message', kind: 'info', text: 'Primeira' },
      { command: 'message', kind: 'error', text: 'Segunda' },
      { command: 'load_page', action: { class: 'Outra' } },
    ), pagina(['outra tela'], { class: 'Outra' }));
    await usuario.click(await screen.findByRole('button', { name: 'Ir' }));
    expect(await screen.findByRole('dialog', { name: 'Informação' })).toHaveTextContent('Primeira');
    await usuario.click(screen.getByRole('button', { name: 'OK' }));
    expect(await screen.findByRole('dialog', { name: 'Erro' })).toHaveTextContent('Segunda');
    expect(pedidos).toHaveLength(2);
    await usuario.click(screen.getByRole('button', { name: 'OK' }));
    expect(await screen.findByText('outra tela')).toBeVisible();
  });

  it('script só chama função registrada', async () => {
    const fn = vi.fn();
    const aviso = vi.spyOn(console, 'warn').mockImplementation(() => {});
    registrarFuncao('imprimir', fn);
    const { usuario } = abrir(pagina([botao('S')]), soComandos(
      { command: 'script', function: 'alert(1)', args: [] }, { command: 'script', function: 'imprimir', args: ['a', 2] },
    ));
    await usuario.click(await screen.findByRole('button', { name: 'S' }));
    await waitFor(() => expect(fn).toHaveBeenCalledWith('a', 2));
    expect(aviso).toHaveBeenCalledOnce();
    aviso.mockRestore();
  });

  it('load_page com form manda os dados do formulário', async () => {
    const f = no('TForm', { name: 'f' }, [no('TEntry', { name: 'a', label: 'A', value: '1' })]);
    const { pedidos, usuario } = abrir(pagina([f, botao('P')]), soComandos({ command: 'load_page', form: 'f', action: { class: 'Outra', post: true } }), soComandos());
    await usuario.click(await screen.findByRole('button', { name: 'P' }));
    await waitFor(() => expect(pedidos[2]).toMatchObject({ class: 'Outra', corpo: { form: { name: 'f', data: { a: '1' } } } }));
  });

  it('dump mostra texto puro', async () => {
    const { usuario } = abrir(pagina([botao('D')]), soComandos({ command: 'dump', title: 'param', text: '<i>{"a": 1}</i>', time: '14:30:00' }));
    await usuario.click(await screen.findByRole('button', { name: 'D' }));
    expect(await screen.findByText('<i>{"a": 1}</i>')).toBeVisible();
  });

  it('reload repete o pedido que abriu a tela', async () => {
    const { pedidos, usuario } = abrir(pagina([botao('R', 'on_x', { static: true })]), soComandos({ command: 'reload' }), pagina(['recarregada']));
    await usuario.click(await screen.findByRole('button', { name: 'R' }));
    expect(await screen.findByText('recarregada')).toBeVisible();
    expect(pedidos[2]).toMatchObject({ class: 'Tela', method: null });
  });
});

describe('motor', () => {
  it('clique duplo em ação que grava manda um pedido só', async () => {
    let soltar!: (r: ReturnType<typeof soComandos>) => void;
    const { pedidos, usuario } = abrir(pagina([no('TForm', { name: 'f' }, [botao('Gravar', 'on_save', { post: true })])]), new Promise((ok) => { soltar = ok; }));
    const b = await screen.findByRole('button', { name: 'Gravar' });
    await usuario.dblClick(b);
    expect(pedidos).toHaveLength(2);
    soltar(soComandos());
    await waitFor(() => expect(screen.getByRole('main')).toHaveAttribute('aria-busy', 'false'));
  });

  it('servidor fora do ar mostra mensagem e deixa tentar de novo', async () => {
    const { usuario } = abrir(pagina([botao('X')]), () => Promise.reject(new TypeError('rede')), soComandos({ command: 'toast', kind: 'info', text: 'voltou' }));
    await usuario.click(await screen.findByRole('button', { name: 'X' }));
    expect(await screen.findByRole('dialog', { name: 'Erro' })).toHaveTextContent('Sem conexão');
    await usuario.click(screen.getByRole('button', { name: 'OK' }));
    await usuario.click(screen.getByRole('button', { name: 'X' }));
    expect(await screen.findByText('voltou')).toBeVisible();
  });

  it('voltar do navegador reabre a tela anterior e avisa que veio do endereço', async () => {
    const { pedidos, usuario } = abrir(pagina([botao('Abrir', 'on_edit', { class: 'Form', params: { id: 3 } })]), pagina(['form'], { class: 'Form' }), pagina(['lista de novo']), pagina(['form de novo'], { class: 'Form' }));
    await usuario.click(await screen.findByRole('button', { name: 'Abrir' }));
    await screen.findByText('form');
    expect(pedidos[1]!.corpo.from_url).toBeUndefined();
    history.back();
    expect(await screen.findByText('lista de novo')).toBeVisible();
    history.forward();
    expect(await screen.findByText('form de novo')).toBeVisible();
    expect(pedidos[3]).toMatchObject({ class: 'Form', method: 'on_edit', corpo: { params: { id: '3' }, from_url: true } });
  });
});

describe('casca', () => {
  it('dois itens com o mesmo nome em grupos diferentes não acendem juntos', async () => {
    casca.menu.push({ label: 'Logs', icon: 'fas:list', items: [{ label: 'Clientes', action: { class: 'LogList' } }] });
    try {
      abrir(pagina(['a'], { class: 'LogList' }));
      const menu = await screen.findByRole('navigation', { name: 'Principal' });
      await waitFor(() => expect(within(menu).getAllByRole('link', { name: 'Clientes' }).map((i) => i.getAttribute('aria-current'))).toEqual([null, 'page']));
    } finally {
      casca.menu.pop();
    }
  });

  it('menu com terceiro nível, item solto e outro site', async () => {
    const antes = casca.menu;
    casca.menu = [
      { label: 'Solto', action: { class: 'SoltoView' } }, { label: 'Ajuda', url: 'https://exemplo.com.br' }, { label: 'Ruim', url: 'javascript:alert(1)' },
      { label: 'Cadastros', items: [{ label: 'Tabelas', items: [{ label: 'Cidades', action: { class: 'Tela' } }] }, { label: 'Outras', items: [{ label: 'Bairros', action: { class: 'BairroList' } }] }] },
    ];
    try {
      const { pedidos, usuario } = abrir(pagina(['oi'], { breadcrumb: null }));
      const menu = await screen.findByRole('navigation', { name: 'Principal' });
      await waitFor(() => expect(within(menu).getByRole('link', { name: 'Cidades' })).toHaveAttribute('aria-current', 'page'));
      expect(within(screen.getByRole('navigation', { name: 'Você está em' })).getAllByRole('listitem').map((l) => l.textContent)).toEqual(['Cadastros', 'Tabelas', 'Cidades']);
      expect(within(menu).queryByRole('link', { name: 'Bairros' })).toBeNull();
      await usuario.click(within(menu).getByRole('button', { name: 'Outras' }));
      expect(within(menu).getByRole('link', { name: 'Bairros' })).toBeVisible();
      expect(within(menu).getByRole('link', { name: 'Ajuda' })).toHaveAttribute('target', '_blank');
      expect(within(menu).getByText('Ruim')).not.toHaveAttribute('href');
      await usuario.click(within(menu).getByRole('link', { name: 'Solto' }));
      expect(pedidos.at(-1)!.class).toBe('SoltoView');
    } finally { casca.menu = antes; }
  });

  it('menu mestre: um botão por módulo, e só os itens do escolhido', async () => {
    casca.layout = { master_menu: true, footer: 'hidden' };
    try {
      const { usuario } = abrir(pagina(['oi']));
      const modulos = await screen.findByRole('navigation', { name: 'Módulos' });
      const menu = screen.getByRole('navigation', { name: 'Principal' });
      await waitFor(() => expect(within(modulos).getByRole('button', { name: 'Visão geral' })).toHaveAttribute('aria-pressed', 'true'));
      expect(within(menu).getAllByRole('link').map((l) => l.textContent)).toEqual(['Início']);
      await usuario.click(within(modulos).getByRole('button', { name: 'Cadastros' }));
      expect(within(menu).getAllByRole('link').map((l) => l.textContent)).toEqual(['Clientes', 'Faturas e cobrança']);
      await usuario.type(screen.getByRole('searchbox', { name: 'Buscar no menu' }), 'inicio');
      expect(within(menu).getByRole('link', { name: 'Início' })).toBeVisible();
      expect(screen.queryByRole('contentinfo')).toBeNull();
    } finally { delete casca.layout; }
  });

  it('páginas em abas: abre, volta, fecha e lembra ao recarregar', async () => {
    casca.layout = { page_tabs: true };
    localStorage.clear();
    try {
      const { usuario, unmount, container } = abrir(pagina(['conteúdo normal']));
      await usuario.click(await screen.findByRole('button', { name: 'Abrir Clientes em aba' }));
      await usuario.click(screen.getByRole('button', { name: 'Abrir Faturas e cobrança em aba' }));
      const abas = screen.getByRole('navigation', { name: 'Páginas abertas' });
      expect(within(abas).getByRole('button', { name: 'Faturas e cobrança' })).toHaveAttribute('aria-current', 'page');
      expect(screen.getByText('conteúdo normal')).not.toBeVisible();
      expect(container.querySelectorAll('iframe')).toHaveLength(2);
      await usuario.click(screen.getByRole('button', { name: 'Fechar Faturas e cobrança' }));
      expect(within(abas).getByRole('button', { name: 'Clientes' })).toHaveAttribute('aria-current', 'page');
      await usuario.click(within(abas).getByRole('button', { name: 'Tela' }));
      expect(screen.getByText('conteúdo normal')).toBeVisible();
      unmount();
      abrir(pagina(['conteúdo normal']));
      expect(await screen.findByRole('button', { name: 'Fechar Clientes' })).toBeVisible();
    } finally { delete casca.layout; localStorage.clear(); }
  });

  it('menu em grupos com busca sem acento, item ativo e migalha', async () => {
    const { pedidos, usuario } = abrir(pagina(['a'], { class: 'ClienteForm', title: 'Editar' }));
    const menu = await screen.findByRole('navigation', { name: 'Principal' });
    await waitFor(() => expect(within(menu).getByRole('link', { name: 'Clientes' })).toHaveAttribute('aria-current', 'page'));
    const migalha = screen.getByRole('navigation', { name: 'Você está em' });
    expect(migalha).toHaveTextContent('CadastrosClientesEditar');
    expect(screen.getByRole('contentinfo')).toHaveTextContent('Demonstração');
    await usuario.click(within(menu).getByRole('button', { name: 'Cadastros' }));
    expect(within(menu).queryByRole('link', { name: 'Clientes' })).toBeNull();
    await usuario.type(screen.getByRole('searchbox', { name: 'Buscar no menu' }), 'cobranca');
    expect(within(menu).getAllByRole('link')).toHaveLength(1);
    await usuario.click(within(menu).getByRole('link', { name: 'Faturas e cobrança' }));
    await waitFor(() => expect(pedidos.at(-1)).toMatchObject({ class: 'FaturaList' }));
  });
  it('aviso da casca aparece no topo e executa a ação', async () => {
    casca.notice = { text: 'Você está na conta de Ana', icon: 'fas:user-check', action: { label: 'Voltar', action: { class: 'LoginForm', method: 'on_end_impersonation', static: true } } };
    try {
      const { pedidos, usuario } = abrir(pagina(['a']));
      const aviso = await screen.findByRole('region', { name: 'Aviso' });
      expect(aviso).toHaveTextContent('Você está na conta de Ana');
      expect(aviso).not.toHaveClass('sempre');
      await usuario.click(within(aviso).getByRole('button', { name: 'Voltar' }));
      await waitFor(() => expect(pedidos.at(-1)).toMatchObject({ class: 'LoginForm', method: 'on_end_impersonation' }));
    } finally { delete casca.notice; }
  });
  it('aviso com always aparece também no computador', async () => {
    casca.notice = { text: 'Esta conta está com a senha padrão', always: true };
    try {
      abrir(pagina(['a']));
      expect(await screen.findByRole('region', { name: 'Aviso' })).toHaveClass('sempre');
    } finally { delete casca.notice; }
  });
  it('layout blank não mostra o menu', async () => {
    abrir(pagina(['entrar'], { layout: 'blank' }));
    expect(await screen.findByText('entrar')).toBeVisible();
    expect(screen.queryByRole('navigation', { name: 'Principal' })).toBeNull();
  });

  it('block_ui, unblock_ui e set_page_title', async () => {
    const { usuario } = abrir(pagina([no('TButton', { label: 'Ir', action: { class: 'T', static: true } })]),
      soComandos({ command: 'script', function: 'block_ui', args: ['Gerando relatório'] }, { command: 'script', function: 'set_page_title', args: ['Relatório'] }),
      soComandos({ command: 'script', function: 'unblock_ui', args: [] }));
    const botao = await screen.findByRole('button', { name: 'Ir' });
    await usuario.click(botao);
    expect(await screen.findByText('Gerando relatório')).toBeVisible();
    expect(document.title).toBe('Relatório | Pylar');
    await usuario.click(botao);
    await waitFor(() => expect(screen.queryByText('Gerando relatório')).toBeNull());
  });
});
