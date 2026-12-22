// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
// Lista de abas usada por TNotebook e BootstrapFormBuilder. Setas, Home e End mudam de aba.
import type { KeyboardEvent } from 'react';

interface Props { base: string; titulos: string[]; atual: number; travadas?: boolean; mudar: (i: number) => void }

export function Abas({ base, titulos, atual, travadas, mudar }: Props) {
  const tecla = (e: KeyboardEvent) => {
    const n = titulos.length;
    const destino = { ArrowRight: (atual + 1) % n, ArrowLeft: (atual - 1 + n) % n, Home: 0, End: n - 1 }[e.key];
    if (destino === undefined || travadas) return;
    e.preventDefault();
    mudar(destino);
    document.getElementById(`${base}_aba_${destino}`)?.focus();
  };
  return (
    <div className="abas" role="tablist" onKeyDown={tecla}>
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
