import { screen, waitFor } from '@testing-library/react';
import { expect, it } from 'vitest';
import type { Comando } from '../src/engine/contrato.ts';
import { abrir, no, pagina, soComandos } from './apoio.tsx';

it('close_window com all fecha todas as janelas', async () => {
  const janela = (classe: string): Comando => ({ command: 'open_window', page: { class: classe, title: classe, target: 'window', tree: no('TPage', {}, [no('TButton', { label: `Sair de ${classe}`, action: { class: 'X', method: 'on_sair', static: true } })]) } });
  const t = abrir({ ...pagina(['base']), commands: [janela('Um'), janela('Dois')] }, soComandos({ command: 'close_window', all: true }));
  const botao = await screen.findByRole('button', { name: 'Sair de Dois' });
  expect(document.querySelectorAll('.janela')).toHaveLength(2);
  await t.usuario.click(botao);
  await waitFor(() => expect(document.querySelectorAll('.janela')).toHaveLength(0));
});
