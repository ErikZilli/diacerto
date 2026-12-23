import { screen, waitFor, within } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { abrir, comErros, no, pagina, soComandos } from './apoio.tsx';

const salvar = { class: 'F', method: 'on_save', params: { origem: 'x' }, post: true };
const linha = (rotulo: string, campo: ReturnType<typeof no>) => ({ kind: 'fields', slots: [[no('TLabel', { value: rotulo })], [campo]] });
const form = (rows: unknown[], extra = {}) => no('BootstrapFormBuilder', {
  name: 'form_x', title: 'Cadastro', pages: [{ title: null, rows }],
  actions: [no('TButton', { name: 'btn_salvar', label: 'Salvar', icon: 'fa:save', class: 'btn-primary', action: salvar })], ...extra,
});

describe('formulário', () => {
  it('desenha rótulo ligado ao campo e manda os dados na ação', async () => {
    const { pedidos, usuario } = abrir(pagina([form([
      linha('Nome', no('TEntry', { name: 'nome', value: 'Ana', required: true })),
      linha('Senha', no('TPassword', { name: 'senha' })),
      linha('Pacote', no('TCombo', { name: 'pacote', items: [['2', 'Completo'], ['1', 'Essencial']], value: '1' })),
      linha('Início', no('TDate', { name: 'inicio', value: '2026-12-22' })),
      { kind: 'fields', slots: [[no('THidden', { name: 'id', value: '7' })]] },
    ])]), soComandos());
    const nome = await screen.findByRole('textbox', { name: /Nome/ });
    expect(screen.getByRole('heading', { name: 'Cadastro' })).toBeVisible();
    await usuario.type(nome, ' Lima');
    await usuario.type(screen.getByLabelText('Senha'), 's3');
    await usuario.selectOptions(screen.getByRole('combobox', { name: 'Pacote' }), 'Completo');
    expect(screen.getByRole('textbox', { name: 'Início' })).toHaveValue('22/12/2026');
    await usuario.clear(screen.getByRole('textbox', { name: 'Início' }));
    await usuario.type(screen.getByRole('textbox', { name: 'Início' }), '01022027');
    await usuario.click(screen.getByRole('button', { name: 'Salvar' }));
    await waitFor(() => expect(pedidos).toHaveLength(2));
    expect(pedidos[1]).toMatchObject({ class: 'F', method: 'on_save', corpo: {
      params: { origem: 'x' },
      form: { name: 'form_x', data: { nome: 'Ana Lima', senha: 's3', pacote: '2', inicio: '01/02/2027', id: '7' } },
    } });
  });

  it('mantém a ordem dos itens do combo e a opção vazia', async () => {
    abrir(pagina([form([linha('Pacote', no('TCombo', { name: 'p', items: [[10, 'Dez'], [2, 'Dois']], default_option: 'Todos' }))])]));
    const combo = await screen.findByRole('combobox', { name: 'Pacote' });
    expect(within(combo).getAllByRole('option').map((o) => o.textContent)).toEqual(['Todos', 'Dez', 'Dois']);
    expect(combo).toHaveValue('');
  });

  it('combo sem opção vazia manda o primeiro item, que é o que aparece na tela', async () => {
    const { pedidos, usuario } = abrir(pagina([form([linha('Pacote', no('TCombo', { name: 'p', items: [['a', 'A'], ['b', 'B']], default_option: false }))])]), soComandos());
    await usuario.click(await screen.findByRole('button', { name: 'Salvar' }));
    await waitFor(() => expect(pedidos[1]?.corpo.form?.data).toEqual({ p: 'a' }));
  });

  it('mostra erro de validação embaixo do campo, abre a aba dele e mantém o digitado', async () => {
    const pages = [
      { title: 'Dados', rows: [linha('Nome', no('TEntry', { name: 'nome' }))] },
      { title: 'Contato', rows: [linha('E-mail', no('TEntry', { name: 'email' }))] },
    ];
    const { usuario } = abrir(pagina([form([], { pages })]), comErros({ form: 'form_x', fields: { email: ['Informe o e-mail'] } }), soComandos());
    await usuario.type(await screen.findByRole('textbox', { name: 'Nome' }), 'Bia');
    expect(screen.queryByRole('textbox', { name: 'E-mail' })).toBeNull();
    await usuario.click(screen.getByRole('button', { name: 'Salvar' }));
    const email = await screen.findByRole('textbox', { name: 'E-mail' });
    expect(email).toHaveAccessibleDescription('Informe o e-mail');
    expect(email).toBeInvalid();
    await waitFor(() => expect(email).toHaveFocus());
    await usuario.click(screen.getByRole('tab', { name: 'Dados' }));
    expect(screen.getByRole('textbox', { name: 'Nome' })).toHaveValue('Bia');
    await usuario.click(screen.getByRole('button', { name: 'Salvar' }));
    await waitFor(() => expect(screen.queryByText('Informe o e-mail')).toBeNull());
  });

  it('erro de campo que não está na tela aparece em mensagem', async () => {
    const { usuario } = abrir(pagina([form([])]), comErros({ form: 'form_x', fields: { sumido: ['Campo X inválido'] } }));
    await usuario.click(await screen.findByRole('button', { name: 'Salvar' }));
    expect(await screen.findByRole('dialog')).toHaveTextContent('Campo X inválido');
  });

  it('máscara, caixa alta e número', async () => {
    const { usuario } = abrir(pagina([form([
      linha('CPF', no('TEntry', { name: 'cpf', mask: '999.999.999-99' })),
      linha('UF', no('TEntry', { name: 'uf', force_case: 'upper', max_length: 2 })),
      linha('Valor', no('TEntry', { name: 'v', numeric_mask: { decimals: 2, decimal_separator: ',', thousand_separator: '.' } })),
    ])]));
    await usuario.type(await screen.findByRole('textbox', { name: 'CPF' }), '12345678901');
    await usuario.type(screen.getByRole('textbox', { name: 'UF' }), 'scx');
    await usuario.type(screen.getByRole('textbox', { name: 'Valor' }), '123456');
    expect(screen.getByRole('textbox', { name: 'CPF' })).toHaveValue('123.456.789-01');
    expect(screen.getByRole('textbox', { name: 'UF' })).toHaveValue('SC');
    expect(screen.getByRole('textbox', { name: 'Valor' })).toHaveValue('1.234,56');
  });

  it('Enter no campo dispara a primeira ação', async () => {
    const { pedidos, usuario } = abrir(pagina([form([linha('Nome', no('TEntry', { name: 'nome' }))])]), soComandos());
    await usuario.type(await screen.findByRole('textbox', { name: 'Nome' }), 'a{Enter}');
    await waitFor(() => expect(pedidos[1]).toMatchObject({ method: 'on_save' }));
  });

  it('senha mostra e esconde', async () => {
    const { usuario } = abrir(pagina([form([linha('Senha', no('TPassword', { name: 's' }))])]));
    const senha = await screen.findByLabelText('Senha');
    expect(senha).toHaveAttribute('type', 'password');
    await usuario.click(screen.getByRole('button', { name: 'Mostrar senha' }));
    expect(senha).toHaveAttribute('type', 'text');
  });

  it('TEntry com toggle_visibility começa escondido e mantém a máscara', async () => {
    const { usuario } = abrir(pagina([form([linha('Chave', no('TEntry', { name: 'k', mask: '999-999', toggle_visibility: true }))])]));
    const chave = await screen.findByLabelText('Chave');
    expect(chave).toHaveAttribute('type', 'password');
    await usuario.type(chave, '123456');
    await usuario.click(screen.getByRole('button', { name: 'Mostrar valor' }));
    expect(chave).toHaveAttribute('type', 'text');
    expect(chave).toHaveValue('123-456');
    await usuario.click(screen.getByRole('button', { name: 'Esconder valor' }));
    expect(chave).toHaveAttribute('type', 'password');
  });

  it('change_action manda o valor novo e o combo dependente recarrega', async () => {
    const { pedidos, usuario } = abrir(pagina([form([
      linha('UF', no('TCombo', { name: 'uf', items: [['SC', 'SC']], change_action: { class: 'F', method: 'on_uf', static: true, post: true } })),
      linha('Cidade', no('TCombo', { name: 'cidade', items: [] })),
      linha('Obs', no('TEntry', { name: 'obs', value: 'x' })),
    ])]), soComandos(
      { command: 'reload_combo', form: 'form_x', field: 'cidade', items: [['1', 'Içara']] },
      { command: 'send_data', form: 'form_x', data: { obs: 'novo' } },
      { command: 'field_state', form: 'form_x', field: 'uf', state: 'disable' },
    ));
    await usuario.selectOptions(await screen.findByRole('combobox', { name: 'UF' }), 'SC');
    expect(await screen.findByRole('option', { name: 'Içara' })).toBeInTheDocument();
    expect(pedidos[1]).toMatchObject({ static: '1', corpo: { form: { data: { uf: 'SC' } } } });
    expect(screen.getByRole('textbox', { name: 'Obs' })).toHaveValue('novo');
    expect(screen.getByRole('combobox', { name: 'UF' })).toBeDisabled();
  });

  it('formulário dentro de formulário não abre outro <form>', async () => {
    const { container } = abrir(pagina([form([{ kind: 'content', slots: [[no('BootstrapFormBuilder', {
      name: 'interno', pages: [{ title: null, rows: [linha('Rua', no('TEntry', { name: 'rua' }))] }],
    })]] }])]));
    await screen.findByRole('textbox', { name: 'Rua' });
    expect(container.querySelectorAll('form')).toHaveLength(1);
  });
});
