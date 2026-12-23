// O JSON vem do Python (tests/test_exemplo_f4.py), não de um exemplo escrito aqui.
import { readFileSync } from 'node:fs';
import { screen, waitFor, within } from '@testing-library/react';
import { expect, it } from 'vitest';
import type { No } from '../../lib/nucleo-react/engine/contrato.ts';
import { abrir, pagina, soComandos } from './apoio.tsx';

const nos = JSON.parse(readFileSync('tests/nucleo-react/do-python.json', 'utf-8')) as No[];

it('desenha todas as peças da F4 com o JSON que o Python gera', async () => {
  const t = abrir(pagina(nos), soComandos());
  await screen.findByText('Texto solto');
  const textos = ['Ver extrato', 'Site', 'Cadastros', 'Primeira', 'Exportar', /Falha de exemplo/, 'Ver aviso', 'Contratos', 'Contrato.pdf', 'cliente', 'Contato', 'Pedro', 'Novo contato', 'Sala 1',
    '21/12 a 04/01', 'Gráfico de barras', 'Gráfico de linhas', 'Gráfico de pizza', 'Receita', /48\.230,50/, 'Aviso de Joana <i>Prates</i>', 'Joana <i>Prates</i>', 'Olá, Joana <i>Prates</i>', /Quinta/];
  for (const texto of textos) expect(screen.getAllByText(texto).length, String(texto)).toBeGreaterThan(0);
  expect(document.querySelector('i')?.textContent).not.toBe('Prates');
  expect(screen.queryByText(/não existe|desconhecid|não foi possível desenhar/i)).toBeNull();
  expect(screen.getByRole('progressbar', { name: 'Meta' })).toHaveAttribute('aria-valuenow', '68');

  await t.usuario.click(screen.getByRole('button', { name: /Exportar/ }));
  const item = screen.getByRole('button', { name: 'Em PDF' });
  expect(item).toHaveAttribute('title', 'Baixa em PDF');
  await t.usuario.click(item);
  await waitFor(() => expect(t.pedidos.at(-1)).toMatchObject({ class: 'ExemploF4', method: 'on_ver' }));
  const lista = screen.getByText(/Terça/).closest('li')!;
  expect(within(lista).getByText('Remarcar')).toBeInTheDocument();
});
