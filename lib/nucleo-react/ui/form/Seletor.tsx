// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Campo de escolha com busca. Base de TCombo (search), TSelect (search), TMultiCombo, TMultiEntry, TMultiSearch, TUniqueSearch e TIcon.
import { useEffect, useMemo, useRef, useState, type KeyboardEvent } from 'react';
import type { ItemDeCombo } from '../../engine/contrato.ts';
import { filtroDe } from '../datagrid/busca.ts';
import { TIcon } from '../base/TIcon.tsx';
import { usePosicao } from '../base/Flutuante.tsx';
import { daParaEscolher, ehGrupo, filtrarComGrupos } from './grupos.tsx';
import { _t } from '../../util/idioma.ts';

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
  /** Itens com >>> (título de grupo) e ### (travado). */
  comGrupos?: boolean;
}
const MAXIMO_NA_LISTA = 200;
const ESPERA_DA_BUSCA = 250;

export function Seletor(p: Props) {
  const [aberto, setAberto] = useState(false);
  const [digitado, setDigitado] = useState<string | null>(null); // null = mostrando o escolhido
  const [marcado, setAtivo] = useState(0);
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
    return p.comGrupos ? filtrarComGrupos(p.itens, serve) : p.itens.filter(([, r]) => serve(r));
  }, [remoto, curto, remotos, q, p.itens, p.comGrupos]);
  const opcoes = achados.slice(0, MAXIMO_NA_LISTA);
  const livre = (i: number) => !!opcoes[i] && (!p.comGrupos || daParaEscolher(opcoes[i]));
  /** Próxima opção que dá para escolher. Sem nenhuma, fica onde está. */
  const andar = (de: number, passo: number) => { let i = de + passo; while (opcoes[i] && !livre(i)) i += passo; return livre(i) ? i : de; };
  const ativo = livre(marcado) ? marcado : andar(marcado, 1);
  const recado = curto ? (p.minimo === 1 ? _t('Digite pelo menos uma letra.') : _t('Digite pelo menos ^1 letras.', p.minimo))
    : remoto && remotos?.q !== q ? _t('Buscando...')
      : !opcoes.length ? _t('Nada encontrado.')
        : achados.length > MAXIMO_NA_LISTA ? _t('Digite para ver mais.') : '';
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
      setAtivo(andar(ativo, e.key === 'ArrowDown' ? 1 : -1));
    } else if (e.key === 'Enter') {
      if (p.livre && q.trim()) { e.preventDefault(); guardarLivre(); }
      else if (temLista) { e.preventDefault(); const o = opcoes[ativo]; if (o && livre(ativo)) escolher(String(o[0])); }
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
          {!p.travado && <button type="button" aria-label={_t('Tirar ^1', rotuloDe(v))} onMouseDown={(e) => e.preventDefault()} onClick={() => tirar(v)}><TIcon icone="fas:xmark" /></button>}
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
        && <button type="button" className="limpar" aria-label={_t('Limpar escolha')} tabIndex={-1} onMouseDown={(e) => e.preventDefault()} onClick={() => { p.mudar([]); fechar(); }}><TIcon icone="fas:xmark" /></button>}
      {temLista && (
        <div ref={painel} className="flutuante lista-de-opcoes" onMouseDown={(e) => e.preventDefault()}>
          <ul role="listbox" id={`${p.id}_lista`} aria-multiselectable={p.multiplo || undefined}>
            {opcoes.map(([k, r], i) => {
              const chave = String(k);
              const escolhida = p.valores.includes(chave);
              if (p.comGrupos && ehGrupo([k, r])) return <li key={chave} role="presentation" className="grupo-de-opcoes">{r}</li>;
              return (
                <li key={chave} id={idDaOpcao(i)} role="option" aria-selected={escolhida} aria-disabled={!livre(i) || (!escolhida && !cabe) || undefined} data-ativo={i === ativo || undefined}
                  onMouseMove={() => { if (i !== ativo && livre(i)) setAtivo(i); }} onClick={(e) => { e.stopPropagation(); if (livre(i)) escolher(chave); }}>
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
