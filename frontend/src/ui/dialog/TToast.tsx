// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
import { useEffect } from 'react';
import { useMotor, type Aviso } from '../../engine/Motor.tsx';
import { TIcon } from '../base/TIcon.tsx';

const ICONES: Record<string, string> = { success: 'fas:circle-check', info: 'fas:circle-info', warning: 'fas:triangle-exclamation', error: 'fas:circle-xmark' };
const LUGARES = ['top left', 'top center', 'top right', 'bottom left', 'bottom center', 'bottom right'];
const lugar = (a: Aviso) => (LUGARES.includes(a.place ?? '') ? a.place! : 'bottom center');

export function Avisos() {
  const { avisos } = useMotor();
  return LUGARES.map((l) => (
    <div key={l} className={`avisos ${l}`} role="status">
      {avisos.filter((a) => lugar(a) === l).map((a) => <TToast key={a.chave} aviso={a} />)}
    </div>
  ));
}

function TToast({ aviso }: { aviso: Aviso }) {
  const { tirarAviso } = useMotor();
  useEffect(() => {
    const t = setTimeout(() => tirarAviso(aviso.chave), aviso.kind === 'error' ? 8000 : 4000);
    return () => clearTimeout(t);
  }, [aviso, tirarAviso]);
  return (
    <div className={`aviso ${aviso.kind}`}>
      <TIcon icone={aviso.icon || ICONES[aviso.kind]} />
      <span className="multilinha">{aviso.text}</span>
      <button type="button" aria-label="Fechar aviso" onClick={() => tirarAviso(aviso.chave)}><TIcon icone="fas:xmark" /></button>
    </div>
  );
}
