// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Lista de abas usada por TNotebook e BootstrapFormBuilder. Setas, Home e End mudam de aba.
import type { KeyboardEvent } from 'react';

interface Props { base: string; titulos: string[]; atual: number; travadas?: boolean; pilulas?: boolean; vertical?: boolean; mudar: (i: number) => void }

export function Abas({ base, titulos, atual, travadas, pilulas, vertical, mudar }: Props) {
  const tecla = (e: KeyboardEvent) => {
    const n = titulos.length;
    const [proxima, anterior] = [(atual + 1) % n, (atual - 1 + n) % n];
    const destino = { ...(vertical ? { ArrowDown: proxima, ArrowUp: anterior } : { ArrowRight: proxima, ArrowLeft: anterior }), Home: 0, End: n - 1 }[e.key as 'Home'] as number | undefined;
    if (destino === undefined || travadas) return;
    e.preventDefault();
    mudar(destino);
    document.getElementById(`${base}_aba_${destino}`)?.focus();
  };
  return (
    <div className={`abas ${pilulas ? 'em-pilulas' : ''}`} role="tablist" aria-orientation={vertical ? 'vertical' : undefined} onKeyDown={tecla}>
      {titulos.map((t, i) => (
        <button key={i} type="button" role="tab" id={`${base}_aba_${i}`} aria-controls={`${base}_painel_${i}`} aria-selected={i === atual}
          tabIndex={i === atual ? 0 : -1} disabled={travadas && i !== atual} onClick={() => mudar(i)}>{t}</button>
      ))}
    </div>
  );
}

export const painelDaAba = (base: string, i: number, atual: number) => ({
  role: 'tabpanel', id: `${base}_painel_${i}`, 'aria-labelledby': `${base}_aba_${i}`, hidden: i !== atual,
});
