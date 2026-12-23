// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
// TPage, TVBox e THBox: só empilham ou alinham os filhos.
import type { No } from '../../engine/contrato.ts';
import { Filhos } from '../Desenho.tsx';

export const TPage = ({ no }: { no: No }) => <div className="pilha" id={no.id}><Filhos nos={no.children} /></div>;
export const TVBox = TPage;
export const THBox = ({ no }: { no: No }) => <div className="fila" id={no.id}><Filhos nos={no.children} /></div>;
