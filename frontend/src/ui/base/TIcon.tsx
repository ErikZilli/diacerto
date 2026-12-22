// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
import { lerIcone } from '../../util/icone.ts';

export function TIcon({ icone, className = '' }: { icone?: string | null; className?: string }) {
  const lido = lerIcone(icone);
  return lido && <i className={`${lido.classe} ico ${lido.fundo ? 'ico-fundo' : ''} ${className}`} style={{ color: lido.cor, backgroundColor: lido.fundo }} aria-hidden="true" />;
}
