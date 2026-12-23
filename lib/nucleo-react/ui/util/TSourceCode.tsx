// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Código com cores. O texto é cortado em pedaços e desenhado como texto, nunca como HTML.
import { useMemo, useState, type CSSProperties } from 'react';
import type { No } from '../../engine/contrato.ts';
import { TIcon } from '../base/TIcon.tsx';
import { _t } from '../../util/idioma.ts';

const PALAVRAS = 'and as assert async await break case catch class const continue def del do echo elif else except export extends False false final finally for foreach from function global if implements import in interface is lambda let new None not null or pass private protected public raise return self static super switch this throw True true try use var while with yield '
  + 'SELECT FROM WHERE JOIN LEFT INNER ON INSERT INTO VALUES UPDATE SET DELETE CREATE TABLE ALTER DROP ORDER GROUP BY HAVING LIMIT OFFSET AND OR NOT NULL PRIMARY KEY';
const PEDACOS = new RegExp([
  String.raw`(?<nota>#(?=[\s!]).*|\/\/.*|--\s.*|\/\*[\s\S]*?\*\/|<!--[\s\S]*?-->)`,
  String.raw`(?<texto>"""[\s\S]*?"""|'''[\s\S]*?'''|"(?:\.|[^"\\n])*"|'(?:\.|[^'\\n])*')`,
  String.raw`(?<numero>\b\d[\d._]*\b)`,
  String.raw`(?<palavra>\b(?:${PALAVRAS.replaceAll(' ', '|')})\b)`,
].join('|'), 'g');

/** Linhas de pedaços [classe, texto]. Pedaço de várias linhas é repartido. */
export function colorir(codigo: string): [string, string][][] {
  const linhas: [string, string][][] = [[]];
  const por = (classe: string, texto: string) => texto.split('\n').forEach((t, i) => {
    if (i) linhas.push([]);
    if (t) linhas.at(-1)!.push([classe, t]);
  });
  let fim = 0;
  for (const m of codigo.matchAll(PEDACOS)) {
    por('', codigo.slice(fim, m.index));
    por(Object.entries(m.groups!).find(([, v]) => v !== undefined)![0], m[0]);
    fim = m.index + m[0].length;
  }
  por('', codigo.slice(fim));
  return linhas;
}

export function TSourceCode({ no }: { no: No }) {
  const p = (no.props ?? {}) as { content?: string; row_numbers?: boolean; colors?: Record<string, string> };
  const codigo = (p.content ?? '').replaceAll('\r\n', '\n').replace(/\n+$/, '');
  const linhas = useMemo(() => colorir(codigo), [codigo]);
  const cores = Object.fromEntries(Object.entries(p.colors ?? {}).map(([parte, cor]) => [`--cod-${parte}`, cor]));
  const [copiado, setCopiado] = useState(false);
  const copiar = async () => {
    try { await navigator.clipboard.writeText(codigo); setCopiado(true); setTimeout(() => setCopiado(false), 2000); } catch { /* sem permissão: a pessoa ainda pode selecionar o texto */ }
  };
  return (
    <div id={no.id} className={`codigo ${p.row_numbers ? 'numerado' : ''}`} style={cores as CSSProperties}>
      <button type="button" className="botao" onClick={() => void copiar()}><TIcon icone={copiado ? 'fas:check green' : 'far:copy'} />{copiado ? _t('Copiado') : _t('Copiar')}</button>
      <pre tabIndex={0}><ol>{linhas.map((l, i) => <li key={i}>{l.length ? l.map(([c, t], j) => (c ? <span key={j} className={`cod-${c}`}>{t}</span> : t)) : '\n'}</li>)}</ol></pre>
    </div>
  );
}
