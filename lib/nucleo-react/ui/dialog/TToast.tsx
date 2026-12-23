// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
import { useEffect, useLayoutEffect, useRef } from 'react';
import { useMotor, type Aviso } from '../../engine/Motor.tsx';
import { despedir } from '../base/movimento.ts';
import { TIcon } from '../base/TIcon.tsx';
import { _t } from '../../util/idioma.ts';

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
  const ref = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    const el = ref.current;
    return () => despedir(el, { opacity: 0 }, 700);
  }, []);
  useEffect(() => {
    const t = setTimeout(() => tirarAviso(aviso.chave), aviso.kind === 'error' ? 8000 : 4000);
    return () => clearTimeout(t);
  }, [aviso, tirarAviso]);
  return (
    <div ref={ref} className={`aviso ${aviso.kind}`}>
      <TIcon icone={aviso.icon || ICONES[aviso.kind]} />
      <span className="multilinha">{aviso.text}</span>
      <button type="button" aria-label={_t('Fechar aviso')} onClick={() => tirarAviso(aviso.chave)}><TIcon icone="fas:xmark" /></button>
    </div>
  );
}
