import { fireEvent, screen, waitFor } from '@testing-library/react';
import { expect, it } from 'vitest';
import { abrir, no, pagina, soComandos } from './apoio.tsx';

it('TElement com popover abre o balão pelo teclado e pelo mouse, com o conteúdo como texto', async () => {
  const popover = { title: 'Termos', content: [no('TElement', { tag: 'div' }, ['Navegador: <b>x</b>'])], side: 'left' };
  abrir(pagina([no('TElement', { tag: 'span', attributes: { class: 'label' }, popover }, ['Sim'])]), soComandos());
  const selo = await screen.findByText('Sim');
  expect(selo).toHaveAttribute('tabindex', '0');
  fireEvent.focus(selo);
  expect(await screen.findByRole('tooltip')).toHaveTextContent('TermosNavegador: <b>x</b>');
  fireEvent.blur(selo);
  await waitFor(() => expect(screen.queryByRole('tooltip')).toBeNull());
  fireEvent.mouseEnter(selo);
  expect(await screen.findByRole('tooltip')).toBeVisible();
});
