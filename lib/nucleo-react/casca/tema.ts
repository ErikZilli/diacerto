// Modo claro ou escuro da tela e do menu (toggleGlobalTheme e toggleMenuTheme do theme.js). O CSS olha
// data-tema e data-menu no <html>. O último modo fica no navegador para a próxima abertura não piscar em claro,
// e porque o aviso de mudança do localStorage chega sozinho às páginas em quadro e às outras abas.
import { useEffect, useState } from 'react';
import type { Tema } from '../engine/contrato.ts';

export type Modo = Tema['main_mode'];
const CHAVE = 'tema';
const COR = /^(#[\da-f]{3,8}|[a-z]+|rgba?\([\d\s.,%/]+\))$/i;

function pintar(tela: Modo, menu: Modo) {
  const raiz = document.documentElement;
  raiz.dataset.tema = tela;
  raiz.dataset.menu = menu;
  // no celular, a barra do aparelho acompanha a cor do topo da tela
  document.querySelector('meta[name="theme-color"]')?.setAttribute('content', tela === 'dark' ? '#1e2226' : '#ffffff');
}

function lembrado(): [Modo, Modo] | null {
  try {
    const [tela, menu] = JSON.parse(localStorage.getItem(CHAVE) ?? '[]') as string[];
    const modo = (v: string | undefined): Modo => (v === 'dark' ? 'dark' : 'light');
    return tela && menu ? [modo(tela), modo(menu)] : null;
  } catch { return null; } // navegador sem armazenamento, ou texto estragado
}

function lembrar(tela: Modo, menu: Modo) {
  pintar(tela, menu);
  try { localStorage.setItem(CHAVE, JSON.stringify([tela, menu])); } catch { /* sem armazenamento: só não lembra */ }
}

/** Antes da primeira tela: a casca ainda não chegou. */
export function comecarTema() {
  const antes = lembrado();
  if (antes) pintar(...antes);
}

/** Aplica o tema da casca. `trocar` muda na hora; gravar na pessoa é de quem chama. */
export function useTema(tema: Tema | undefined) {
  const [modos, setModos] = useState<[Modo, Modo]>(() => lembrado() ?? ['light', 'dark']);
  useEffect(() => { if (tema) setModos([tema.main_mode, tema.menu_mode]); }, [tema]);
  const [tela, menu] = modos;
  useEffect(() => { if (tema) lembrar(tela, menu); }, [tema, tela, menu]);
  useEffect(() => {
    const mudou = (e: StorageEvent) => { const novos = e.key === CHAVE && lembrado(); if (novos) setModos(novos); };
    window.addEventListener('storage', mudou);
    return () => window.removeEventListener('storage', mudou);
  }, []);
  useEffect(() => {
    const raiz = document.documentElement;
    raiz.classList.toggle('em-caixa', !!tema?.box_layout);
    raiz.classList.toggle('menos-movimento', !!tema?.respect_reduced_motion);
    for (const [nome, cor] of [['--menu-escuro', tema?.menu_dark_color], ['--menu-claro', tema?.menu_light_color]] as const) {
      if (cor && COR.test(cor)) raiz.style.setProperty(nome, cor); else raiz.style.removeProperty(nome);
    }
    const endereco = tema?.stylesheet;
    if (!endereco || !/^\/temas\/[\w-]+\.css$/.test(endereco) || document.querySelector(`link[href="${endereco}"]`)) return;
    document.head.append(Object.assign(document.createElement('link'), { rel: 'stylesheet', href: endereco }));
  }, [tema]);
  return { tela, menu, trocar: (novo: { tela?: Modo; menu?: Modo }) => setModos([novo.tela ?? tela, novo.menu ?? menu]) };
}
