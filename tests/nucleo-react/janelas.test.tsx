import { screen, waitFor } from '@testing-library/react';
import { expect, it } from 'vitest';
import type { Comando } from '../../lib/nucleo-react/engine/contrato.ts';
import { abrir, casca, no, pagina, soComandos } from './apoio.tsx';

it('close_window com all fecha todas as janelas', async () => {
  const janela = (classe: string): Comando => ({ command: 'open_window', page: { class: classe, title: classe, target: 'window', tree: no('TPage', {}, [no('TButton', { label: `Sair de ${classe}`, action: { class: 'X', method: 'on_sair', static: true } })]) } });
  const t = abrir({ ...pagina(['base']), commands: [janela('Um'), janela('Dois')] }, soComandos({ command: 'close_window', all: true }));
  const botao = await screen.findByRole('button', { name: 'Sair de Dois' });
  expect(document.querySelectorAll('.janela')).toHaveLength(2);
  await t.usuario.click(botao);
  await waitFor(() => expect(document.querySelectorAll('.janela')).toHaveLength(0));
});

it('a cortina abre ao lado, sem trocar a tela, e fecha', async () => {
  const cortina = pagina(['Lista de avisos'], { class: 'Avisos', title: 'Avisos', container: 'adianti_right_panel' });
  const t = abrir(pagina([no('TButton', { label: 'Ver avisos', action: { class: 'Avisos' } })]), cortina);
  await t.usuario.click(await screen.findByRole('button', { name: 'Ver avisos' }));
  const painel = await screen.findByRole('dialog', { name: 'Avisos' });
  expect(painel.className).toContain('cortina');
  expect(painel.textContent).toContain('Lista de avisos');
  expect(screen.getByText('Ver avisos')).toBeTruthy();
  await t.usuario.click(screen.getByRole('button', { name: 'Fechar janela' }));
  await waitFor(() => expect(document.querySelector('.cortina')).toBeNull());
});

it('aberta pelo endereço, a cortina é a própria tela', async () => {
  abrir(pagina(['Lista de avisos'], { container: 'adianti_right_panel' }));
  expect(await screen.findByText('Lista de avisos')).toBeTruthy();
  expect(document.querySelector('.janela')).toBeNull();
});

it('reload_shell busca a casca de novo, com as mensagens', async () => {
  const acao = { class: 'SystemMessageList' };
  const t = abrir(pagina([no('TButton', { label: 'Ler', action: { class: 'X', static: true } })]), soComandos({ command: 'script', function: 'reload_shell' }));
  const botao = await screen.findByRole('button', { name: 'Ler' });
  expect(screen.queryByRole('button', { name: /^Mensagens/ })).toBeNull();
  casca.messages = { count: 1, items: [{ label: 'Joana', text: 'Oi', action: acao }], actions: [{ label: 'Ver todas', action: acao }] };
  try {
    await t.usuario.click(botao);
    await t.usuario.click(await screen.findByRole('button', { name: 'Mensagens: 1' }));
    expect(screen.getByRole('button', { name: /Joana/ })).toBeTruthy();
    await t.usuario.click(screen.getByRole('button', { name: 'Ver todas' }));
    expect(t.pedidos.at(-1)!.class).toBe('SystemMessageList');
  } finally { delete casca.messages; }
});

it('cortina sobre cortina: a de trás aparece 20px por nível', async () => {
  const cortina = (classe: string) => pagina([no('TButton', { label: `Abrir de ${classe}`, action: { class: 'Outra' } })], { class: classe, title: classe, container: 'adianti_right_panel' });
  const t = abrir(pagina([no('TButton', { label: 'Abrir', action: { class: 'Um' } })]), cortina('Um'), cortina('Dois'));
  await t.usuario.click(await screen.findByRole('button', { name: 'Abrir' }));
  await t.usuario.click(await screen.findByRole('button', { name: 'Abrir de Um' }));
  const frente = await screen.findByRole('dialog', { name: 'Dois' });
  const atras = document.querySelector<HTMLElement>('.cortina[aria-label="Um"]')!;
  expect([atras.style.getPropertyValue('--desvio'), frente.style.getPropertyValue('--desvio')]).toEqual(['20px', '']);
  expect(frente).toHaveClass('sobre-cortina');
});

it('Trace: mostra o último pedido e os dados, sem a senha', async () => {
  casca.layout = { trace: true };
  casca.footer = { left: 'Matriz' };
  try {
    const t = abrir(pagina([no('TButton', { label: 'Ir', action: { class: 'X', method: 'on_ir', static: true, params: { id: 7, password: 'abc', code: '654321' } } })]), soComandos());
    await t.usuario.click(await screen.findByRole('button', { name: 'Ir' }));
    await t.usuario.click(screen.getByRole('button', { name: 'Trace' }));
    const painel = screen.getByRole('region', { name: 'Depuração' });
    expect(painel).toHaveTextContent('"method": "on_ir"');
    await t.usuario.click(screen.getByRole('button', { name: 'Dados' }));
    expect(painel).toHaveTextContent('"id": 7');
    expect(painel).toHaveTextContent('•••');
    expect(painel).not.toHaveTextContent('abc');
    expect(painel).not.toHaveTextContent('654321'); // o segundo fator
    await t.usuario.click(screen.getByRole('button', { name: 'Girar o painel' }));
    expect(painel).toHaveClass('de-lado');
    await t.usuario.click(screen.getByRole('button', { name: 'Fechar' }));
    expect(screen.queryByRole('region', { name: 'Depuração' })).toBeNull();
  } finally { delete casca.layout; delete casca.footer; }
});
