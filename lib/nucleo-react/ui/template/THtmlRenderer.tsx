// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Modelo com variáveis. O servidor manda o modelo já em nós e os valores à parte: valor entra só como texto.
import { useMemo } from 'react';
import type { Filho, No } from '../../engine/contrato.ts';
import { Filhos } from '../Desenho.tsx';

type Valores = Record<string, unknown>;
/** Do mais interno para o mais externo. `caminho` acha o componente de um item de lista. */
interface Escopo { valores: Valores; caminho: string }
interface Props { template?: Filho[]; data?: Valores; components?: Record<string, No> }

const VARIAVEL = /\{\{\s*([\w.]+)\s*\}\}/g;
const ehObjeto = (v: unknown): v is Valores => typeof v === 'object' && v !== null && !Array.isArray(v);

/** Só propriedade que veio no JSON: nada herdado, como constructor. */
function ler(nome: string, escopos: Escopo[]): unknown {
  const partes = nome.split('.');
  const dono = escopos.find((e) => Object.hasOwn(e.valores, partes[0]!));
  return partes.reduce<unknown>((v, parte) => (ehObjeto(v) && Object.hasOwn(v, parte) ? v[parte] : undefined), dono?.valores);
}
const textoDoValor = (v: unknown) => (v === null || v === undefined || typeof v === 'object' ? '' : String(v));
/** Uma passada só: {{x}} dentro de um valor continua sendo texto. */
const trocar = (t: string, escopos: Escopo[]) => t.replace(VARIAVEL, (_, nome: string) => textoDoValor(ler(nome, escopos)));

export function montarModelo(modelo: Filho[] | undefined, escopos: Escopo[], componentes: Record<string, No>): Filho[] {
  return (modelo ?? []).flatMap((n): Filho[] => {
    if (typeof n === 'string') {
      const sozinha = /^\s*\{\{\s*([\w.]+)\s*\}\}\s*$/.exec(n)?.[1];
      const chave = sozinha && escopos.map((e) => e.caminho + sozinha).find((c) => Object.hasOwn(componentes, c));
      return [chave ? componentes[chave]! : trocar(n, escopos)];
    }
    if (typeof n !== 'object' || n === null) return [n];
    if (n.type === 'TSection') {
      const nome = String(n.props?.name ?? '');
      const valor = ler(nome, escopos);
      const base = escopos[0]!.caminho + nome;
      if (Array.isArray(valor)) return valor.flatMap((item, i) => montarModelo(n.children, [{ valores: ehObjeto(item) ? item : {}, caminho: `${base}.${i}.` }, ...escopos], componentes));
      if (ehObjeto(valor)) return montarModelo(n.children, [{ valores: valor, caminho: `${base}.` }, ...escopos], componentes);
      return valor === true ? montarModelo(n.children, escopos, componentes) : [];
    }
    const atributos = n.type === 'TElement' && ehObjeto(n.props?.attributes) ? n.props.attributes : null;
    return [{
      ...n, children: montarModelo(n.children, escopos, componentes),
      ...(atributos && { props: { ...n.props, attributes: Object.fromEntries(Object.entries(atributos).map(([k, v]) => [k, typeof v === 'string' ? trocar(v, escopos) : v])) } }),
    }];
  });
}

export function THtmlRenderer({ no }: { no: No }) {
  const nos = useMemo(() => {
    const p = (no.props ?? {}) as Props;
    return montarModelo(p.template, [{ valores: p.data ?? {}, caminho: '' }], p.components ?? {});
  }, [no]);
  return <div id={no.id} className="modelo"><Filhos nos={nos} /></div>;
}
