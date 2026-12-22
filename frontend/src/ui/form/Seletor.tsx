// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
// Campo de escolha com busca. Base de TCombo (search), TSelect (search), TMultiCombo, TMultiEntry, TMultiSearch, TUniqueSearch e TIcon.
import { useEffect, useMemo, useRef, useState, type KeyboardEvent } from 'react';
import type { ItemDeCombo } from '../../engine/contrato.ts';
import { filtroDe } from '../datagrid/busca.ts';
import { TIcon } from '../base/TIcon.tsx';
import { usePosicao } from '../base/Flutuante.tsx';

interface Props {
  id: string; aria: Record<string, string | boolean | undefined>; travado?: boolean; placeholder?: string;
  valores: string[]; mudar: (valores: string[]) => void;
  itens: ItemDeCombo[];
  /** Busca no servidor. Sem ela, filtra os itens recebidos. */
  buscar?: (q: string) => Promise<ItemDeCombo[]>;
  minimo?: number;
  multiplo?: boolean; maximo?: number;
  /** Aceita texto que não está na lista (TMultiEntry). */
  livre?: boolean;
  semBusca?: boolean; semLimpar?: boolean;
  /** Mostra a chave como ícone ao lado do texto (TIcon). */
  comIcone?: boolean;
}
const MAXIMO_NA_LISTA = 200;
const ESPERA_DA_BUSCA = 250;

export function Seletor(p: Props) {
  const [aberto, setAberto] = useState(false);
  const [digitado, setDigitado] = useState<string | null>(null); // null = mostrando o escolhido
  const [ativo, setAtivo] = useState(0);
  const [remotos, setRemotos] = useState<{ q: string; itens: ItemDeCombo[] } | null>(null);
  const caixa = useRef<HTMLDivElement>(null);
  const entrada = useRef<HTMLInputElement>(null);
  const painel = useRef<HTMLDivElement>(null);
  const rotulos = useRef(new Map<string, string>());
  for (const [k, r] of p.itens) rotulos.current.set(String(k), r);
  const rotuloDe = (k: string) => rotulos.current.get(k) ?? k;

  const q = digitado ?? '';
  const curto = !!p.buscar && q.length < (p.minimo ?? 0);
  const buscar = useRef(p.buscar);
  buscar.current = p.buscar;
  const remoto = !!p.buscar;

  useEffect(() => {
    if (!remoto || !aberto || curto) return;
    let vale = true;
    const t = setTimeout(async () => {
      const itens = await buscar.current!(q);
      if (!vale) return;
      for (const [k, r] of itens) rotulos.current.set(String(k), r);
      setRemotos({ q, itens });
      setAtivo(0);
    }, ESPERA_DA_BUSCA);
    return () => { vale = false; clearTimeout(t); };
  }, [remoto, aberto, curto, q]);

  const achados = useMemo(() => {
    if (remoto) return curto || remotos?.q !== q ? [] : remotos.itens;
    const serve = filtroDe(q);
    return p.itens.filter(([, r]) => serve(r));
  }, [remoto, curto, remotos, q, p.itens]);
  const opcoes = achados.slice(0, MAXIMO_NA_LISTA);
  const recado = curto ? `Digite pelo menos ${p.minimo} letra${p.minimo === 1 ? '' : 's'}.`
    : remoto && remotos?.q !== q ? 'Buscando...'
      : !opcoes.length ? 'Nada encontrado.'
        : achados.length > MAXIMO_NA_LISTA ? 'Digite para ver mais.' : '';
  const temLista = aberto && !p.travado && (!p.livre || p.itens.length > 0);
  usePosicao(caixa, painel, temLista, { largura: true });
  useEffect(() => { painel.current?.querySelector('[data-ativo]')?.scrollIntoView?.({ block: 'nearest' }); }, [ativo, temLista]);

  const cabe = !p.multiplo || !p.maximo || p.valores.length < p.maximo;
  const fechar = () => { setAberto(false); setDigitado(null); };
  const escolher = (chave: string) => {
    if (!p.multiplo) { p.mudar([chave]); fechar(); return; }
    if (p.valores.includes(chave)) p.mudar(p.valores.filter((v) => v !== chave));
    else if (cabe) p.mudar([...p.valores, chave]);
    setDigitado(null);
  };
  const tirar = (chave: string) => { p.mudar(p.valores.filter((v) => v !== chave)); entrada.current?.focus(); };
  const guardarLivre = () => {
    const t = q.trim();
    if (t && cabe && !p.valores.includes(t)) p.mudar([...p.valores, t]);
    setDigitado(null);
  };
  const abrir = () => { if (!aberto) { setAberto(true); setAtivo(Math.max(0, p.itens.findIndex(([k]) => String(k) === p.valores[0]))); } };

  const tecla = (e: KeyboardEvent) => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      if (!aberto) return abrir();
      setAtivo((a) => Math.max(0, Math.min(opcoes.length - 1, a + (e.key === 'ArrowDown' ? 1 : -1))));
    } else if (e.key === 'Enter') {
      if (p.livre && q.trim()) { e.preventDefault(); guardarLivre(); }
      else if (temLista) { e.preventDefault(); const o = opcoes[ativo]; if (o) escolher(String(o[0])); }
    } else if (e.key === 'Escape' && aberto) {
      e.preventDefault();
      e.stopPropagation();
      fechar();
    } else if (e.key === 'Backspace' && !q && p.multiplo && p.valores.length) p.mudar(p.valores.slice(0, -1));
  };
  const sair = () => {
    if (p.livre) guardarLivre();
    // Apagou o texto de uma escolha única: quer deixar vazio.
    else if (!p.multiplo && digitado === '' && p.valores.length && !p.semLimpar) p.mudar([]);
    fechar();
  };
  const idDaOpcao = (i: number) => `${p.id}_op_${i}`;
  const escolhido = !p.multiplo && p.valores[0] !== undefined ? rotuloDe(p.valores[0]) : '';

  return (
    <div ref={caixa} className={`seletor entrada ${p.travado ? 'travado' : ''} ${p.livre && !p.itens.length ? 'livre' : ''}`} onClick={() => { if (!p.travado) entrada.current?.focus(); }}>
      {p.multiplo && p.valores.map((v) => (
        <span className="ficha" key={v}>{rotuloDe(v)}
          {!p.travado && <button type="button" aria-label={`Tirar ${rotuloDe(v)}`} onMouseDown={(e) => e.preventDefault()} onClick={() => tirar(v)}><TIcon icone="fas:xmark" /></button>}
        </span>
      ))}
      {p.comIcone && p.valores[0] && <TIcon icone={p.valores[0]} />}
      <input
        ref={entrada} id={p.id} type="text" role="combobox" autoComplete="off" aria-autocomplete="list" aria-expanded={temLista} aria-controls={`${p.id}_lista`}
        aria-activedescendant={temLista && opcoes[ativo] ? idDaOpcao(ativo) : undefined} {...p.aria}
        value={digitado ?? escolhido} placeholder={p.valores.length ? '' : p.placeholder} disabled={p.travado} readOnly={p.semBusca}
        onChange={(e) => { setDigitado(e.target.value); setAberto(true); setAtivo(0); }}
        onClick={() => { abrir(); if (!p.multiplo) entrada.current?.select(); }} onKeyDown={tecla} onBlur={sair}
      />
      {!p.multiplo && !p.semLimpar && !!p.valores.length && !p.travado
        && <button type="button" className="limpar" aria-label="Limpar escolha" tabIndex={-1} onMouseDown={(e) => e.preventDefault()} onClick={() => { p.mudar([]); fechar(); }}><TIcon icone="fas:xmark" /></button>}
      {temLista && (
        <div ref={painel} className="flutuante lista-de-opcoes" onMouseDown={(e) => e.preventDefault()}>
          <ul role="listbox" id={`${p.id}_lista`} aria-multiselectable={p.multiplo || undefined}>
            {opcoes.map(([k, r], i) => {
              const chave = String(k);
              const marcado = p.valores.includes(chave);
              return (
                <li key={chave} id={idDaOpcao(i)} role="option" aria-selected={marcado} aria-disabled={(!marcado && !cabe) || undefined} data-ativo={i === ativo || undefined}
                  onMouseMove={() => { if (i !== ativo) setAtivo(i); }} onClick={(e) => { e.stopPropagation(); escolher(chave); }}>
                  {p.comIcone && <TIcon icone={chave} />}{r}
                </li>
              );
            })}
          </ul>
          {recado && <p role="status">{recado}</p>}
        </div>
      )}
    </div>
  );
}
