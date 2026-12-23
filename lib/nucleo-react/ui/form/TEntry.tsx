// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
import { useEffect, useMemo, useState, type ReactNode } from 'react';
import type { Acao, No } from '../../engine/contrato.ts';
import { aplicarMascara, aplicarMascaraNumerica, lerNumero, type MascaraNumerica } from '../../util/mascara.ts';
import { TIcon } from '../base/TIcon.tsx';
import { publicarBusca } from '../datagrid/busca.ts';
import { useSugestoes } from './sugestoes.tsx';
import { CaixaDoCampo, texto, useCampo, useCursor } from './TField.tsx';
import { _t } from '../../util/idioma.ts';

export interface PropsDeEntrada {
  mask?: string; numeric_mask?: MascaraNumerica; max_length?: number; min_length?: number; input_type?: string;
  force_case?: 'upper' | 'lower'; completion?: string[]; completion_service?: Acao; delimiter?: string; autocomplete?: boolean; exit_on_enter?: boolean;
  inner_icon?: { icon: string; side?: 'left' | 'right' }; toggle_visibility?: boolean;
}
const TIPOS = new Set(['text', 'email', 'tel', 'url', 'search', 'number', 'color']);

export function formatarTexto(v: string, p: Pick<PropsDeEntrada, 'force_case' | 'max_length'>): string {
  const t = p.force_case === 'upper' ? v.toUpperCase() : p.force_case === 'lower' ? v.toLowerCase() : v;
  return p.max_length ? t.slice(0, p.max_length) : t;
}

export const TEntry = ({ no }: { no: No }) => <Entrada no={no} />;
const NUMERO: MascaraNumerica = { decimals: 2, decimal_separator: ',', thousand_separator: '.' };
export const TNumeric = ({ no }: { no: No }) => <Entrada no={{ ...no, props: { ...no.props, numeric_mask: { ...NUMERO, ...(no.props?.numeric_mask as object) } } }} />;

/** `depois` recebe se o campo está travado e desenha algo colado nele (TSeekButton). */
export function Entrada({ no, depois }: { no: No; depois?: (travado: boolean) => ReactNode }) {
  const p = (no.props ?? {}) as PropsDeEntrada;
  const ler = useMemo(() => (v: unknown) => (p.numeric_mask ? lerNumero(v, p.numeric_mask) : texto(v)), [p.numeric_mask]);
  const c = useCampo(no, { ler });
  const cursor = useCursor(c.valor);
  const [visivel, setVisivel] = useState(false);
  const dica = visivel ? _t('Esconder valor') : _t('Mostrar valor');
  const mascara = c.form?.mascaras[c.nome] ?? p.mask;
  const mascarado = !!(mascara || p.numeric_mask || p.force_case);
  const tipo = !mascarado && p.input_type && TIPOS.has(p.input_type) ? p.input_type : 'text';

  // O datagrid com busca rápida escuta este valor pelo nome do campo.
  useEffect(() => { publicarBusca(c.nome, c.valor); }, [c.nome, c.valor]);
  useEffect(() => () => publicarBusca(c.nome, ''), [c.nome]);

  const formatar = (v: string) => {
    if (p.numeric_mask) v = aplicarMascaraNumerica(v, p.numeric_mask);
    else if (mascara) v = aplicarMascara(v, mascara);
    return formatarTexto(v, p);
  };
  const novas = c.form?.sugestoes[c.nome];
  const sugestoes = useSugestoes({
    id: c.id, campo: cursor.ref, valor: c.valor, travado: c.travado, textos: novas ?? p.completion, servico: novas ? undefined : p.completion_service,
    separador: p.delimiter, escolher: (v) => c.mudar(formatar(v)),
  });
  const entrada = (
      <span className={p.toggle_visibility ? 'com-icone right' : p.inner_icon ? `com-icone ${p.inner_icon.side ?? 'right'}` : 'sem-icone'}>
        <input
          ref={cursor.ref} id={c.id} name={c.nome} type={p.toggle_visibility && !visivel ? 'password' : tipo} className={`entrada ${p.numeric_mask ? 'numero' : ''}`}
          value={c.valor} placeholder={c.p.placeholder} disabled={c.travado} maxLength={p.max_length} minLength={p.min_length}
          inputMode={p.numeric_mask || /^[9!\W]+$/.test(mascara ?? '') ? 'numeric' : undefined}
          autoComplete={p.autocomplete === false || p.toggle_visibility ? 'off' : undefined} {...sugestoes.aria} {...c.aria}
          onChange={(e) => { if (mascarado) cursor.guardar(e.target); c.mudar(formatar(e.target.value)); sugestoes.digitou(); }}
          onKeyDown={(e) => { if (!sugestoes.tecla(e) && p.exit_on_enter && e.key === 'Enter') { e.preventDefault(); e.currentTarget.blur(); } }}
          onBlur={() => { sugestoes.fechar(); if (c.valor === '-') c.mudar(''); c.aoSair(); }}
        />
        {p.toggle_visibility
          ? <button type="button" className="botao-interno" aria-label={dica} title={dica} disabled={c.travado}
              onClick={() => setVisivel(!visivel)}><TIcon icone={visivel ? 'far:eye-slash' : 'far:eye'} /></button>
          : p.inner_icon && <TIcon icone={p.inner_icon.icon} />}
      </span>
  );
  return (
    <CaixaDoCampo {...c}>
      {depois ? <div className="junto">{entrada}{depois(c.travado)}</div> : entrada}
      {sugestoes.painel}
    </CaixaDoCampo>
  );
}
