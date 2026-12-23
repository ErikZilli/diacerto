// Páginas em abas (createPageTab, closePageTab e goFirstPageTab do theme.js). A primeira aba é a tela normal; cada
// uma das outras é um quadro, que continua como está enquanto a pessoa vai e volta.
import { useEffect, useState } from 'react';
import type { Casca, ItemDeMenu } from '../engine/contrato.ts';
import { urlDaAcao } from '../engine/endereco.ts';
import { TIcon } from '../ui/base/TIcon.tsx';
import { urlDoSistema } from '../util/url.ts';
import { _t } from '../util/idioma.ts';

interface AbaDePagina { rotulo: string; url: string; classe?: string }

/** As abas voltam ao recarregar, no mesmo navegador e para a mesma pessoa, como na origem. */
export function usePaginasEmAbas(casca: Casca, paginaAtual: number | undefined) {
  const ligadas = !!casca.layout?.page_tabs && !!casca.user;
  const chave = `${casca.app.name}.${casca.user?.role ?? casca.user?.name ?? ''}.abas`;
  const [abas, setAbas] = useState<AbaDePagina[]>(() => (ligadas ? guardadas(chave) : []));
  const [ativa, setAtiva] = useState<string | null>(null);
  useEffect(() => {
    if (!ligadas) return;
    try { localStorage.setItem(chave, JSON.stringify(abas)); } catch { /* sem armazenamento: só não volta */ }
  }, [ligadas, chave, abas]);
  useEffect(() => setAtiva(null), [paginaAtual]); // tela nova na área normal: é ela que aparece
  return {
    ligadas, abas, ativa: abas.some((a) => a.url === ativa) ? ativa : null,
    /** Tela da aba que está à vista: é ela que fica acesa no menu. */
    classe: abas.find((a) => a.url === ativa)?.classe,
    mostrar: setAtiva,
    abrir: (item: ItemDeMenu) => {
      const url = urlDaAcao(item.action!);
      if (!abas.some((a) => a.url === url)) setAbas([...abas, { rotulo: item.label, url, classe: item.action!.class }]);
      setAtiva(url);
    },
    fechar: (url: string) => {
      const ficam = abas.filter((a) => a.url !== url);
      setAbas(ficam);
      if (ativa === url) setAtiva(ficam.at(-1)?.url ?? null);
    },
  };
}

function guardadas(chave: string): AbaDePagina[] {
  try {
    const lidas = JSON.parse(localStorage.getItem(chave) ?? '[]') as AbaDePagina[];
    return lidas.filter((a) => typeof a?.rotulo === 'string' && urlDoSistema(a.url)).slice(0, 20);
  } catch { return []; }
}

export function BarraDeAbas({ paginas: { abas, ativa, mostrar, fechar }, titulo }: { paginas: ReturnType<typeof usePaginasEmAbas>; titulo: string }) {
  return (
    <nav className="paginas-em-abas" aria-label={_t('Páginas abertas')}>
      <button type="button" aria-current={ativa === null ? 'page' : undefined} onClick={() => mostrar(null)}><TIcon icone="fas:house" />{titulo}</button>
      {abas.map((a) => (
        <span key={a.url} className={a.url === ativa ? 'atual' : undefined}>
          <button type="button" aria-current={a.url === ativa ? 'page' : undefined} onClick={() => mostrar(a.url)}>{a.rotulo}</button>
          <button type="button" className="fechar-aba" aria-label={_t('Fechar ^1', a.rotulo)} onClick={() => fechar(a.url)}><TIcon icone="fas:xmark" /></button>
        </span>
      ))}
    </nav>
  );
}

export function QuadrosDasAbas({ paginas: { abas, ativa } }: { paginas: ReturnType<typeof usePaginasEmAbas> }) {
  return abas.map((a) => <iframe key={a.url} className="quadro-da-aba" src={a.url} title={a.rotulo} hidden={a.url !== ativa} />);
}
