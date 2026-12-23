// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Sugestões do TEntry, de uma lista fixa ou de um serviço. Quem não escolhe nenhuma fica com o que digitou.
import { useEffect, useRef, useState, type KeyboardEvent, type RefObject } from 'react';
import type { Acao } from '../../engine/contrato.ts';
import { useMotor } from '../../engine/Motor.tsx';
import { usePosicao } from '../base/Flutuante.tsx';
import { filtroDe } from '../datagrid/busca.ts';

interface Opcoes {
  id: string; campo: RefObject<HTMLInputElement | null>; valor: string; travado?: boolean;
  textos?: string[]; servico?: Acao;
  /** Completa só o pedaço depois do último separador: "Içara, Cri". */
  separador?: string;
  escolher: (valor: string) => void;
}
const MAXIMO = 50;
const ESPERA = 250;

export function useSugestoes({ id, campo, valor, travado, textos, servico, separador, escolher }: Opcoes) {
  const { consultar } = useMotor();
  const [aberto, setAberto] = useState(false);
  const [ativo, setAtivo] = useState(-1); // -1: Enter continua sendo do formulário
  const [remotos, setRemotos] = useState<{ q: string; textos: string[] } | null>(null);
  const painel = useRef<HTMLDivElement>(null);
  const existe = !!servico || !!textos?.length;

  const corte = separador && valor.includes(separador) ? valor.lastIndexOf(separador) + separador.length : 0;
  const digitado = valor.slice(corte).trimStart();
  const q = digitado.trim();

  const refServico = useRef(servico);
  refServico.current = servico;
  const remoto = !!servico;
  useEffect(() => {
    if (!remoto || !aberto || !q) return;
    let vale = true;
    const t = setTimeout(async () => {
      const s = refServico.current!;
      const r = await consultar({ ...s, params: { ...s.params, value: q } });
      if (vale) setRemotos({ q, textos: Array.isArray(r) ? r.map(String) : [] });
    }, ESPERA);
    return () => { vale = false; clearTimeout(t); };
  }, [remoto, aberto, q, consultar]);

  const achados = !aberto || !q || travado ? [] : remoto ? (remotos?.q === q ? remotos.textos : []) : (textos ?? []).filter(filtroDe(q));
  const lista = achados.filter((t) => t !== q).slice(0, MAXIMO);
  const mostra = lista.length > 0;
  usePosicao(campo, painel, mostra, { largura: true });
  useEffect(() => { painel.current?.querySelector('[data-ativo]')?.scrollIntoView?.({ block: 'nearest' }); }, [ativo]);

  const pegar = (texto: string) => { escolher(valor.slice(0, valor.length - digitado.length) + texto); setAberto(false); setAtivo(-1); };
  return {
    digitou: () => { if (existe) { setAberto(true); setAtivo(-1); } },
    fechar: () => setAberto(false),
    /** Devolve true quando a tecla foi usada pela lista. */
    tecla: (e: KeyboardEvent): boolean => {
      if (!mostra) return false;
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') setAtivo(Math.max(-1, Math.min(lista.length - 1, ativo + (e.key === 'ArrowDown' ? 1 : -1))));
      else if (e.key === 'Enter' && lista[ativo] !== undefined) pegar(lista[ativo]);
      else if (e.key === 'Escape') { e.stopPropagation(); setAberto(false); } else return false;
      e.preventDefault();
      return true;
    },
    aria: existe ? {
      role: 'combobox', autoComplete: 'off', 'aria-autocomplete': 'list', 'aria-expanded': mostra, 'aria-controls': `${id}_lista`,
      'aria-activedescendant': mostra && ativo >= 0 ? `${id}_op_${ativo}` : undefined,
    } as const : {},
    painel: mostra && (
      <div ref={painel} className="flutuante lista-de-opcoes" onMouseDown={(e) => e.preventDefault()}>
        <ul role="listbox" id={`${id}_lista`}>
          {lista.map((t, i) => <li key={t} id={`${id}_op_${i}`} role="option" aria-selected={i === ativo} data-ativo={i === ativo || undefined} onMouseMove={() => { if (i !== ativo) setAtivo(i); }} onClick={() => pegar(t)}>{t}</li>)}
        </ul>
      </div>
    ),
  };
}
