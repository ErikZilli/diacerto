// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
import type { No } from '../../engine/contrato.ts';
import { Filhos } from '../Desenho.tsx';
import { Formulario } from './EstadoDoForm.tsx';
import { texto } from './TField.tsx';

export function TForm({ no }: { no: No }) {
  return <Formulario nome={texto(no.props?.name) || 'my_form'}><Filhos nos={no.children} /></Formulario>;
}
