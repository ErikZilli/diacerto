// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
import type { No } from '../../engine/contrato.ts';
import { useCampo } from './TField.tsx';

export function THidden({ no }: { no: No }) {
  const c = useCampo(no, { oculto: true });
  return <input type="hidden" id={c.id} name={c.p.name} value={c.valor} />;
}
