import { fireEvent, screen, waitFor, within } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import type { No } from '../../lib/nucleo-react/engine/contrato.ts';
import { registrarFuncao } from '../../lib/nucleo-react/engine/funcoes.ts';
import { abrir, comErros, no, pagina, soComandos } from './apoio.tsx';

const el = (tag: string, children: No['children'], attributes = {}) => no('TElement', { tag, attributes }, children);
const ultimo = (t: ReturnType<typeof abrir>) => t.pedidos.at(-1)!;
/** Abre com as peças e espera a página aparecer. */
async function mostrar(...pecas: No[]) {
  const t = abrir(pagina([...pecas, el('p', ['pronto'])]), soComandos());
  await screen.findByText('pronto');
  return t;
}

describe('o que faltava da F3', () => {
  it('TLikertScale escolhe, chama a ação e a função registrada, e vai no envio', async () => {
    const funcao = vi.fn();
    registrarFuncao('mudou_nota', funcao);
    const t = await mostrar(no('TForm', { name: 'f' }, [
      no('TLikertScale', { name: 'nota', label: 'Nota', items: [['1', 'Ruim'], ['2', 'Boa']], value: 1, change_action: { class: 'F', method: 'on_nota', static: true, post: true }, change_function: 'mudou_nota' }),
    ]));
    const grupo = screen.getByRole('radiogroup', { name: 'Nota' });
    expect(within(grupo).getByRole('radio', { name: 'Ruim' })).toBeChecked();
    await t.usuario.click(within(grupo).getByRole('radio', { name: 'Boa' }));
    await waitFor(() => expect(ultimo(t).method).toBe('on_nota'));
    expect(ultimo(t).corpo.form!.data).toEqual({ nota: '2' });
    expect(ultimo(t).corpo.params).toMatchObject({ _field_name: 'nota' });
    expect(funcao).toHaveBeenCalledOnce();
  });

  it('THtmlEditor avisa quando o texto passa do limite em bytes', async () => {
    await mostrar(no('TForm', { name: 'f' }, [
      no('THtmlEditor', { name: 'a', label: 'Cabe', value: `<p>${'x'.repeat(1000)}</p>`, max_bytes: 2048 }),
      no('THtmlEditor', { name: 'b', label: 'Passa', value: `<p>${'é'.repeat(1500)}</p>`, max_bytes: 2048 }),
    ]));
    expect(screen.getAllByRole('alert')).toHaveLength(1);
    expect(screen.getByRole('alert')).toHaveTextContent('Texto grande demais: 3 KB. O limite é de 2 KB, contando as imagens.');
  });

  it('THtmlEditor: o HTML digitado passa pela limpeza e vai no envio', async () => {
    const t = abrir(pagina([no('TForm', { name: 'f' }, [no('THtmlEditor', { name: 'a', label: 'Texto', value: '<p>oi</p>' }), no('TButton', { label: 'Gravar', action: { class: 'X', method: 'on_x', post: true } })])]), comErros({ form: 'f', fields: {} }));
    await t.usuario.click(await screen.findByRole('button', { name: 'Ver o HTML' }));
    const fonte = screen.getByRole('textbox', { name: 'HTML' });
    expect(fonte).toHaveValue('<p>oi</p>');
    await t.usuario.clear(fonte);
    await t.usuario.type(fonte, '<p style="color: red; position: fixed">novo</p><script>x</script>');
    await t.usuario.click(screen.getByRole('button', { name: 'Gravar' }));
    expect(ultimo(t).corpo.form).toEqual({ name: 'f', data: { a: '<p style="color: red">novo</p>' } });
  });

  it('TModalForm liga rótulos, envia com Enter e mostra o erro no campo', async () => {
    const t = abrir(pagina([no('TModalForm', {
      name: 'entrar', title: 'Entrar',
      rows: [
        { kind: 'content', children: ['Use sua conta.'] },
        { kind: 'field', label: 'Usuário', field: no('TEntry', { name: 'login' }), floating: true },
        { kind: 'field', label: 'Senha', field: no('TPassword', { name: 'senha' }) },
      ],
      actions: [no('TButton', { label: 'Continuar', action: { class: 'L', method: 'on_login', post: true } })],
      footer_actions: [no('TActionLink', { value: 'Criar conta', action: { class: 'Conta' } })],
    })]), comErros({ form: 'entrar', fields: { senha: ['Senha inválida.'] } }));
    await t.usuario.type(await screen.findByLabelText('Usuário'), 'ana');
    await t.usuario.type(screen.getByLabelText('Senha'), 'x{Enter}');
    await screen.findByText('Senha inválida.');
    expect(ultimo(t).corpo.form).toEqual({ name: 'entrar', data: { login: 'ana', senha: 'x' } });
    expect(screen.getByRole('heading', { name: 'Entrar' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Criar conta' })).toHaveAttribute('href', expect.stringContaining('class=Conta'));
  });

  it('TFieldList chama a função registrada com os dados da linha', async () => {
    const funcao = vi.fn();
    registrarFuncao('copiar_linha', funcao);
    const t = await mostrar(no('TForm', { name: 'f' }, [no('TFieldList', {
      name: 'itens', fields: [{ label: 'Nome', field: no('TEntry', { name: 'nome' }) }], rows: [{ nome: 'a' }, { nome: 'b' }],
      row_actions: [{ title: 'Copiar nome', icon: 'fas:copy', function: 'copiar_linha' }],
    })]));
    await t.usuario.click(screen.getAllByRole('button', { name: 'Copiar nome' })[1]!);
    expect(funcao).toHaveBeenCalledWith(expect.objectContaining({ _row_index: 1, _row_data: { nome: 'b' }, _field_name: 'itens' }));
    expect(t.pedidos).toHaveLength(1);
  });

  it('TFile amplia a imagem do próprio sistema, e nunca a de fora', async () => {
    const t = await mostrar(no('TForm', { name: 'f' }, [
      no('TFile', { name: 'foto', popover: { title: 'Foto do cliente' }, value: { file_id: '1', file_name: 'a.png', url: '/arquivo/1' } }),
      no('TFile', { name: 'fora', popover: {}, value: { file_id: '2', file_name: 'b.png', url: 'https://fora.com/b.png' } }),
    ]));
    await t.usuario.hover(screen.getByText('a.png'));
    const balao = await screen.findByRole('tooltip');
    expect(balao).toHaveTextContent('Foto do cliente');
    expect(within(balao).getByRole('img', { name: 'a.png' })).toHaveAttribute('src', '/arquivo/1');
    await t.usuario.hover(screen.getByText('b.png'));
    expect(screen.queryByRole('tooltip')).toBeNull();
  });
});

describe('THtmlRenderer', () => {
  const modelo = (template: unknown[], data: unknown, components = {}) => no('THtmlRenderer', { template, data, components });

  it('troca variáveis em texto e atributo, repete seção e desenha componente', async () => {
    await mostrar(modelo([
      el('h3', ['Olá, {{pessoa.nome}}{{nao_tem}}!']),
      el('a', ['Abrir'], { href: '/ver?id={{id}}' }),
      no('TSection', { name: 'itens' }, [el('p', ['{{id}}: {{descricao}}']), '{{botao}}']),
      no('TSection', { name: 'vazia' }, [el('p', ['escondido'])]),
      no('TSection', { name: 'aviso' }, [el('p', ['aparece'])]),
    ], { id: 7, pessoa: { nome: 'Joana' }, itens: [{ descricao: 'Visita' }, { id: 8, descricao: 'Tapete' }], vazia: [], aviso: true },
    { 'itens.1.botao': no('TButton', { label: 'Tirar' }) }));
    expect(screen.getByRole('heading', { name: 'Olá, Joana!' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Abrir' })).toHaveAttribute('href', '/ver?id=7');
    expect(screen.getByText('7: Visita')).toBeInTheDocument();
    expect(screen.getByText('8: Tapete')).toBeInTheDocument();
    expect(screen.getAllByRole('button', { name: 'Tirar' })).toHaveLength(1);
    expect(screen.queryByText('escondido')).toBeNull();
    expect(screen.getByText('aparece')).toBeInTheDocument();
  });

  it('valor não vira marcação, nó, variável nem endereço perigoso', async () => {
    const { container } = await mostrar(modelo([
      el('p', ['{{texto}}'], { class: 'alvo' }), el('b', ['{{no}}']), el('a', ['Ir'], { href: '{{url}}' }), el('i', ['{{constructor}}{{pessoa.toString}}']),
    ], { texto: '<img src=x onerror=alert(1)> {{segredo}}', segredo: '123', no: no('TButton', { label: 'Injetado' }), url: 'java\nscript:alert(1)', pessoa: {} }));
    expect(container.querySelector('.alvo')).toHaveTextContent('<img src=x onerror=alert(1)> {{segredo}}');
    expect(container.querySelector('.alvo img')).toBeNull();
    expect(screen.queryByRole('button', { name: 'Injetado' })).toBeNull();
    expect(screen.getByText('Ir')).not.toHaveAttribute('href');
    expect(container.querySelector('i:not(.ico)')).toHaveTextContent(/^$/);
  });
});

describe('peças simples', () => {
  it('imagem embutida só em formato sem script, e modelo sem tag ou atributo perigoso', async () => {
    const { container } = await mostrar(no('TImage', { src: 'data:image/png;base64,iVBO', alt: 'Ponto' }), no('TImage', { src: 'data:image/svg+xml;base64,PHN2', alt: 'Vetor' }),
      no('THtmlRenderer', { data: { a: 'x' }, template: [el('script', ['alert(1)']), el('iframe', ['quadro'], { srcdoc: '{{a}}' }), el('p', ['limpo'], { onclick: '{{a}}', style: 'position:fixed;color:red', '{{a}}': '1' })] }));
    expect(screen.getByRole('img', { name: 'Ponto' })).toBeInTheDocument();
    expect(screen.queryByRole('img', { name: 'Vetor' })).toBeNull();
    expect(container.querySelector('script, iframe, [srcdoc], [onclick]')).toBeNull();
    expect(screen.getByText('limpo').getAttributeNames()).toEqual(['style']);
    expect(screen.getByText('limpo')).toHaveAttribute('style', 'color: red;');
  });

  it('TTextDisplay esconde e mostra; THyperLink barra endereço perigoso', async () => {
    const t = await mostrar(
      no('TTextDisplay', { value: 'R$ 10,00', toggle_visibility: true, decoration: 'b', size: 12, color: 'url(x)' }),
      no('THyperLink', { value: 'Site', href: 'https://exemplo.com' }), no('THyperLink', { value: 'Ruim', href: 'javascript:alert(1)' }),
    );
    expect(screen.queryByText('R$ 10,00')).toBeNull();
    await t.usuario.click(screen.getByRole('button', { name: 'Mostrar valor' }));
    expect(screen.getByText('R$ 10,00').getAttribute('style')).toBe('font-size: 12pt; font-weight: bold;');
    expect(screen.getByRole('link', { name: 'Site' })).toHaveAttribute('rel', 'noopener noreferrer');
    expect(screen.queryByRole('link', { name: 'Ruim' })).toBeNull();
  });

  it('TActionLink chama ação ou função e respeita disabled', async () => {
    const funcao = vi.fn();
    registrarFuncao('abrir_ajuda', funcao);
    const t = await mostrar(no('TActionLink', { value: 'Ver', action: { class: 'X', method: 'on_ver', static: true } }),
      no('TActionLink', { value: 'Ajuda', function: 'abrir_ajuda' }), no('TActionLink', { value: 'Travado', action: { class: 'X', disabled: true } }));
    await t.usuario.click(screen.getByRole('button', { name: 'Ajuda' }));
    expect(funcao).toHaveBeenCalledOnce();
    await t.usuario.click(screen.getByRole('link', { name: 'Ver' }));
    await waitFor(() => expect(ultimo(t).method).toBe('on_ver'));
    expect(screen.queryByRole('link', { name: 'Travado' })).toBeNull();
  });

  it('TImage desenha ícone com fundo ou imagem segura', async () => {
    const { container } = await mostrar(no('TImage', { icon: 'fas:user #ffffff #2b6cd0' }), no('TImage', { src: '/logo.png', alt: 'Logo' }), no('TImage', { src: 'data:text/html,x', alt: 'Ruim' }));
    expect(container.querySelector('.fa-user')).toHaveStyle({ color: '#ffffff', backgroundColor: '#2b6cd0' });
    expect(screen.getByRole('img', { name: 'Logo' })).toHaveAttribute('src', '/logo.png');
    expect(screen.queryByRole('img', { name: 'Ruim' })).toBeNull();
  });

  it('TBreadCrumb, TPageStep, TPillBar e TProgressBar dizem onde a pessoa está', async () => {
    const itens = [{ label: 'Um', action: { class: 'X' } }, { label: 'Dois', action: { class: 'Y' } }, { label: 'Três' }];
    await mostrar(no('TBreadCrumb', { id: 't', items: itens, selected: 'Dois' }), no('TPageStep', { items: itens, selected: 'Dois' }), no('TPillBar', { items: itens, selected_index: 0 }),
      no('TProgressBar', { value: 140, mask: '{value} de 100', label: 'Meta' }));
    expect(screen.getAllByText('Dois').map((e) => e.closest('[aria-current]')?.getAttribute('aria-current')).slice(0, 2)).toEqual(['page', 'step']);
    expect(within(screen.getByRole('list', { name: 'Etapas' })).getByText('Um').closest('li')).toHaveClass('completa');
    expect(screen.getByRole('progressbar', { name: 'Meta' })).toHaveAttribute('aria-valuenow', '100');
    expect(screen.getByText('140 de 100')).toBeInTheDocument();
  });

  it('TDropDown separa seções e chama a ação', async () => {
    const t = await mostrar(no('TDropDown', { label: 'Mais', items: [{ kind: 'header', label: 'Exportar' }, { label: 'PDF', action: { class: 'X', method: 'on_pdf', static: true } }, { kind: 'separator' }] }));
    await t.usuario.click(screen.getByRole('button', { name: 'Mais' }));
    expect(screen.getByText('Exportar')).toBeInTheDocument();
    await t.usuario.click(screen.getByRole('button', { name: 'PDF' }));
    await waitFor(() => expect(ultimo(t).method).toBe('on_pdf'));
    expect(screen.queryByText('Exportar')).toBeNull();
  });

  it('TExceptionView e TSourceCode mostram texto, nunca marcação', async () => {
    const { container } = await mostrar(no('TExceptionView', { message: 'Falhou <b>x</b>', trace: [{ file: 'app/a.py', line: 10, call: 'A.b' }] }),
      no('TSourceCode', { content: 'def f():  # <img>\n    return "oi"\n', row_numbers: true }));
    expect(screen.getByRole('alert')).toHaveTextContent('Falhou <b>x</b>');
    expect(screen.getByText(/app\/a\.py/)).toBeInTheDocument();
    expect(container.querySelectorAll('.codigo li')).toHaveLength(2);
    expect(container.querySelector('.codigo img')).toBeNull();
    expect(screen.getByText('return')).toHaveClass('cod-palavra');
    expect(screen.getByText('# <img>')).toHaveClass('cod-nota');
  });

  it('TCalendar manda ano, mês e dia', async () => {
    const t = await mostrar({ ...no('TCalendar', { year: 2026, month: 12, selected_days: [22], highlight_weekend: true, action: { class: 'X', method: 'on_dia', static: true } }), id: 'cal' });
    expect(screen.getByText('Dezembro 2026')).toBeInTheDocument();
    expect(document.querySelectorAll('#cal button')).toHaveLength(31);
    expect(screen.getByRole('button', { name: '22' })).toHaveAttribute('aria-pressed', 'true');
    await t.usuario.click(screen.getByRole('button', { name: '5' }));
    await waitFor(() => expect(ultimo(t).corpo.params).toEqual({ year: 2026, month: 12, day: 5 }));
  });

  it('TTimeline agrupa por data e TTreeView abre e chama', async () => {
    const t = await mostrar(
      no('TTimeline', { items: [
        { id: 1, label: '22/12/2026', time: '10:00', title: 'Pagou', children: ['Fatura 1'], icon: 'fas:check', actions: [{ label: 'Ver', action: { class: 'X', method: 'on_ver', static: true } }] },
        { id: 2, label: '22/12/2026', title: 'Ligou' }, { id: 3, label: '21/12/2026', title: 'Entrou' },
      ] }),
      no('TTreeView', { collapsed: true, item_action: { class: 'X', method: 'on_item', static: true }, items: [{ key: 'p', label: 'Pasta', items: [{ key: 'a', label: 'Arquivo' }] }] }),
    );
    expect(screen.getAllByText('22/12/2026')).toHaveLength(1);
    await t.usuario.click(screen.getByRole('button', { name: 'Ver' }));
    await waitFor(() => expect(ultimo(t).method).toBe('on_ver'));
    expect(screen.queryByText('Arquivo')).toBeNull();
    await t.usuario.click(screen.getByRole('button', { name: 'Pasta' }));
    await t.usuario.click(screen.getByRole('button', { name: 'Arquivo' }));
    await waitFor(() => expect(ultimo(t).corpo.params).toEqual({ key: 'a', value: 'Arquivo' }));
  });
});

describe('TCardView e TIconView', () => {
  const x = (method: string, params = {}) => ({ class: 'X', method, static: true, params });

  it('TCardView: ação, grupo, clique padrão e busca', async () => {
    const t = await mostrar(no('TForm', { name: 'f' }, [no('TEntry', { name: 'busca', label: 'Buscar' })]), no('TCardView', {
      search: 'busca', actions: [{ label: 'Editar', icon: 'far:edit' }, { label: 'Excluir', icon: 'fas:trash' }], action_groups: [{ title: 'Mais', actions: [1] }], default_click: { head: true, body: false },
      items: [
        { id: 1, title: ['Joana'], children: ['Pacote A'], search_text: 'joana', actions: [x('on_edit', { id: 1 }), x('on_delete', { id: 1 })] },
        { id: 2, title: ['Élcio'], children: ['Pacote B'], search_text: 'Élcio', actions: [x('on_edit', { id: 2 }), null] },
      ],
    }));
    expect(screen.getAllByRole('button', { name: 'Editar' })).toHaveLength(2);
    expect(screen.getAllByRole('button', { name: 'Mais' })).toHaveLength(1);
    await t.usuario.click(screen.getByText('Joana'));
    await waitFor(() => expect(ultimo(t).corpo.params).toEqual({ id: 1 }));
    await t.usuario.type(screen.getByLabelText('Buscar'), 'elcio');
    expect(screen.queryByText('Joana')).toBeNull();
    expect(screen.getByText('Élcio')).toBeInTheDocument();
  });

  it('TIconView: menu, duplo clique e mover', async () => {
    const t = await mostrar(no('TIconView', { double_click: true, move_action: x('on_mover'), items: [
      { id: 1, icon: 'fas:file', label: 'nota.pdf', info: { id: 1 }, drag: true, menu: [{ label: 'Abrir', action: x('on_abrir', { id: 1 }) }] },
      { id: 2, icon: 'fas:folder', label: 'Notas', info: { id: 2 }, drop: true, menu: [] },
    ] }));
    const arquivo = screen.getByText('nota.pdf').closest('li')!;
    await t.usuario.dblClick(screen.getByText('nota.pdf'));
    await waitFor(() => expect(ultimo(t).method).toBe('on_abrir'));
    fireEvent.contextMenu(arquivo);
    await t.usuario.click(screen.getByRole('button', { name: 'Abrir' }));
    const dataTransfer = { setData: vi.fn(), effectAllowed: '' };
    fireEvent.dragStart(arquivo, { dataTransfer });
    fireEvent.drop(screen.getByText('Notas').closest('li')!, { dataTransfer });
    await waitFor(() => expect(ultimo(t).corpo.params).toEqual({ source_id: 1, target_id: 2 }));
  });
});
