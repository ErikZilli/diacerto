// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
import type { No } from '../../engine/contrato.ts';
import { Filhos } from '../Desenho.tsx';
import { Formulario } from './EstadoDoForm.tsx';
import { texto } from './TField.tsx';

export function TForm({ no }: { no: No }) {
  return <Formulario nome={texto(no.props?.name) || 'my_form'}><Filhos nos={no.children} /></Formulario>;
}
