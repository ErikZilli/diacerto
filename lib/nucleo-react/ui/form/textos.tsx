// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// TText, TSeekButton, TSpinner, TSlider, TColor, TIcon (campo) e TFormSeparator.
import { useRef } from 'react';
import type { Acao, ItemDeCombo, No } from '../../engine/contrato.ts';
import { TIcon } from '../base/TIcon.tsx';
import { Desenho } from '../Desenho.tsx';
import { ICONES } from './icones.ts';
import { Seletor } from './Seletor.tsx';
import { Entrada, formatarTexto } from './TEntry.tsx';
import { CaixaDoCampo, medida, texto, useAcionar, useCampo } from './TField.tsx';
import { _t } from '../../util/idioma.ts';

export function TText({ no }: { no: No }) {
  const p = (no.props ?? {}) as { height?: string | number; max_length?: number; force_case?: 'upper' | 'lower'; vertical_resize?: boolean };
  const area = useRef<HTMLTextAreaElement>(null);
  const inserir = (conteudo: string) => {
    const el = area.current;
    if (!el) return;
    const [de, ate] = [el.selectionStart, el.selectionEnd];
    c.mudar(formatarTexto(el.value.slice(0, de) + conteudo + el.value.slice(ate), p));
    requestAnimationFrame(() => el.setSelectionRange(de + conteudo.length, de + conteudo.length));
  };
  const c = useCampo(no, { extras: { inserir } });
  return (
    <CaixaDoCampo {...c}>
      <textarea ref={area} id={c.id} name={c.nome} className="entrada area" style={{ height: medida(p.height), resize: p.vertical_resize === false ? 'none' : 'vertical' }}
        value={c.valor} placeholder={c.p.placeholder} disabled={c.travado} maxLength={p.max_length} {...c.aria}
        onChange={(e) => c.mudar(formatarTexto(e.target.value, p))} onBlur={() => c.aoSair()} />
    </CaixaDoCampo>
  );
}

export function TSeekButton({ no }: { no: No }) {
  const p = (no.props ?? {}) as { name?: string; action?: Acao; icon?: string; auxiliar?: No };
  const acionar = useAcionar(texto(p.name));
  return (
    <>
      <Entrada no={no} depois={(travado) => (
        <button type="button" className="botao" aria-label={_t('Procurar')} title={_t('Procurar')} disabled={travado || !p.action} onClick={() => acionar(p.action)}><TIcon icone={p.icon ?? 'fas:magnifying-glass'} /></button>
      )} />
      {p.auxiliar && <Desenho no={{ ...p.auxiliar, props: { rotulo_aria: p.auxiliar.props?.label, ...p.auxiliar.props } }} />}
    </>
  );
}

export function TSpinner({ no }: { no: No }) {
  const p = (no.props ?? {}) as { min?: number; max?: number; step?: number; stepper?: boolean };
  const c = useCampo(no);
  const passo = Number(p.step) || 1;
  const [min, max] = [p.min ?? -Infinity, p.max ?? Infinity];
  const casas = Math.max(...[passo, p.min ?? 0].map((n) => String(n).split('.')[1]?.length ?? 0));
  const atual = Number(c.valor.replace(',', '.'));
  const guardar = (n: number) => {
    const novo = Math.min(max, Math.max(min, n)).toFixed(casas);
    if (novo === c.valor) return;
    c.mudar(novo);
    c.aoMudar();
  };
  const somar = (n: number) => { if (!c.travado) guardar(c.valor && Number.isFinite(atual) ? atual + n * passo : Math.max(min, 0)); };
  const sair = () => {
    if (!c.valor) c.aoMudar();
    else if (Number.isFinite(atual)) guardar(atual);
    else c.mudar('');
    c.aoSair();
  };
  const botao = (rotulo: string, icone: string, n: number, limite: boolean) => (
    <button type="button" className="botao" tabIndex={-1} aria-label={rotulo} disabled={c.travado || limite} onClick={() => somar(n)}><TIcon icone={icone} /></button>
  );
  return (
    <CaixaDoCampo {...c}>
      <div className="junto passo">
        {p.stepper !== false && botao(_t('Diminuir'), 'fas:minus', -1, !!c.valor && atual <= min)}
        <input id={c.id} name={c.nome} type="text" inputMode="decimal" role="spinbutton" aria-valuenow={c.valor && Number.isFinite(atual) ? atual : undefined} aria-valuemin={p.min} aria-valuemax={p.max}
          className="entrada numero" value={c.valor} disabled={c.travado} {...c.aria} onChange={(e) => c.mudar(e.target.value.replace(/[^\d.,-]/g, ''))} onBlur={sair}
          onKeyDown={(e) => { if (e.key === 'ArrowUp' || e.key === 'ArrowDown') { e.preventDefault(); somar(e.key === 'ArrowUp' ? 1 : -1); } }} />
        {p.stepper !== false && botao(_t('Aumentar'), 'fas:plus', 1, !!c.valor && atual >= max)}
      </div>
    </CaixaDoCampo>
  );
}

export function TSlider({ no }: { no: No }) {
  const p = (no.props ?? {}) as { min?: number; max?: number; step?: number };
  const min = p.min ?? 0;
  const c = useCampo(no, { ler: (v) => texto(v) || String(min) });
  const avisado = useRef(c.valor);
  // Arrastar muda o valor a cada passo; o servidor só fica sabendo quando a pessoa solta.
  const soltar = () => { if (avisado.current !== c.valor) { avisado.current = c.valor; c.aoMudar(); } };
  return (
    <CaixaDoCampo {...c}>
      <div className="deslizante">
        <input id={c.id} name={c.nome} type="range" min={min} max={p.max ?? 100} step={p.step ?? 1} value={c.valor} disabled={c.travado} {...c.aria}
          onChange={(e) => c.mudar(e.target.value)} onPointerUp={soltar} onKeyUp={soltar} onBlur={soltar} />
        <output htmlFor={c.id}>{c.valor}</output>
      </div>
    </CaixaDoCampo>
  );
}

const COR = /^#[\da-f]{6}$/i;
export function TColor({ no }: { no: No }) {
  const c = useCampo(no);
  const avisado = useRef(c.valor);
  const avisar = (v: string) => { if (avisado.current !== v) { avisado.current = v; c.aoMudar(); } };
  const sair = () => {
    const curta = /^#?([\da-f])([\da-f])([\da-f])$/i.exec(c.valor);
    const v = curta ? `#${curta.slice(1).map((x) => x + x).join('')}` : /^[\da-f]{6}$/i.test(c.valor) ? `#${c.valor}` : c.valor;
    const certo = COR.test(v) ? v.toLowerCase() : '';
    if (certo !== c.valor) c.mudar(certo);
    avisar(certo);
  };
  return (
    <CaixaDoCampo {...c}>
      <div className="junto cor">
        <input type="color" aria-label={_t('Escolher cor')} className={c.valor ? '' : 'sem-cor'} value={COR.test(c.valor) ? c.valor : '#ffffff'} disabled={c.travado} onChange={(e) => c.mudar(e.target.value)} onBlur={sair} />
        <input id={c.id} name={c.nome} type="text" className="entrada" maxLength={7} placeholder={c.p.placeholder ?? '#rrggbb'} value={c.valor} disabled={c.travado} {...c.aria}
          onChange={(e) => c.mudar(e.target.value)} onBlur={sair} />
      </div>
    </CaixaDoCampo>
  );
}

export function CampoDeIcone({ no }: { no: No }) {
  const p = (no.props ?? {}) as { items?: ItemDeCombo[] };
  const c = useCampo(no);
  return (
    <CaixaDoCampo {...c}>
      <Seletor id={c.id} aria={c.aria} travado={c.travado} itens={c.itens(p.items ?? ICONES)} valores={c.valores} comIcone placeholder={c.p.placeholder ?? _t('Escolha um ícone')}
        mudar={([v = '']) => { c.mudar(v); c.aoMudar(); }} />
    </CaixaDoCampo>
  );
}

export function TFormSeparator({ no }: { no: No }) {
  const p = (no.props ?? {}) as { text?: string; font_color?: string; font_size?: string | number; separator_color?: string };
  return <h3 id={no.id} className="separador" style={{ color: p.font_color, fontSize: medida(p.font_size), borderColor: p.separator_color }}>{p.text}</h3>;
}
