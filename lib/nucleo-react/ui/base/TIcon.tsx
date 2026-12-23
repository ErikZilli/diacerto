// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
import { lerIcone } from '../../util/icone.ts';

export function TIcon({ icone, className = '' }: { icone?: string | null; className?: string }) {
  const lido = lerIcone(icone);
  return lido && <i className={`${lido.classe} ico ${lido.fundo ? 'ico-fundo' : ''} ${className}`} style={{ color: lido.cor, backgroundColor: lido.fundo }} aria-hidden="true" />;
}
