// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
import type { No } from '../../engine/contrato.ts';
import { useCampo } from './TField.tsx';

export function THidden({ no }: { no: No }) {
  const c = useCampo(no, { oculto: true });
  return <input type="hidden" id={c.id} name={c.nome} value={c.valor} />;
}
