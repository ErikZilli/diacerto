import { useEffect, useRef, useState } from 'react';
import { Casca, Trilha } from './casca/Casca.tsx';
import { useTema } from './casca/tema.ts';
import { registrarFuncao } from './engine/funcoes.ts';
import { ProvedorDoMotor, useMotor } from './engine/Motor.tsx';
import { rolagemAoTopo } from './ui/base/movimento.ts';
import { Desenho } from './ui/Desenho.tsx';
import { Dialogos } from './ui/dialog/Dialogos.tsx';
import { Avisos } from './ui/dialog/TToast.tsx';
import { Trace } from './ui/dialog/Trace.tsx';
import { Janelas } from './ui/dialog/TWindow.tsx';
import { Protecao } from './ui/Protecao.tsx';
import './ui/registro.ts';
import { _t } from './util/idioma.ts';

function Conteudo() {
  const { pagina, casca, ocupado, janelas } = useMotor();
  const main = useRef<HTMLElement>(null);
  const tema = useTema(casca?.theme);
  const anterior = useRef<{ classe: string; foco: string } | null>(null);
  const classe = pagina?.class;
  // Dentro de um TPageFrame só interessa a página.
  const noQuadro = window.parent !== window;
  const comCasca = !!casca && !noQuadro && pagina?.layout !== 'blank';

  // Mesma tela recarregada: devolve o foco ao campo em que a pessoa estava. Tela nova: começa do topo.
  useEffect(() => {
    if (!classe) return;
    const antes = anterior.current;
    if (antes?.classe === classe) { if (antes.foco) document.getElementById(antes.foco)?.focus(); }
    else if (antes) { window.scrollTo(rolagemAoTopo()); main.current?.focus({ preventScroll: true }); }
    anterior.current = { classe, foco: '' };
  }, [pagina?.chave, classe]);

  useEffect(() => { if (pagina) document.title = [pagina.title, casca?.app.name].filter(Boolean).join(' | '); }, [pagina, casca]);

  // Funções da origem que o servidor chama pelo comando script.
  const [trace, setTrace] = useState(false);
  const [bloqueio, setBloqueio] = useState<string | null>(null);
  const nomeDoApp = casca?.app.name;
  useEffect(() => {
    registrarFuncao('block_ui', (mensagem) => setBloqueio(typeof mensagem === 'string' && mensagem ? mensagem : _t('Aguarde...')));
    registrarFuncao('unblock_ui', () => setBloqueio(null));
    registrarFuncao('set_page_title', (titulo) => { document.title = [String(titulo ?? ''), nomeDoApp].filter(Boolean).join(' | '); });
  }, [nomeDoApp]);
  useEffect(() => setBloqueio(null), [pagina?.chave]);

  const conteudo = (
    <main ref={main} tabIndex={-1} aria-busy={ocupado} className={noQuadro ? 'no-quadro' : comCasca ? '' : 'solta'}
      onFocus={(e) => { if (anterior.current) anterior.current.foco = (e.target as HTMLElement).id; }}>
      {pagina && comCasca && <Trilha casca={casca} />}
      {pagina && <Protecao key={pagina.chave}><Desenho no={pagina.tree} /></Protecao>}
    </main>
  );
  return (
    <>
      <div className="carregando" hidden={!ocupado} />
      {comCasca ? <Casca casca={casca} tema={tema} abrirTrace={() => setTrace(!trace)}>{conteudo}</Casca> : conteudo}
      {bloqueio && <div className="bloqueio" role="status"><p>{bloqueio}</p></div>}
      <Janelas />
      <Dialogos centrados={!!casca?.theme?.centered_dialogs} />{!janelas.length && <Avisos />}<Trace aberto={trace} aoFechar={() => setTrace(false)} />
    </>
  );
}

export function App({ buscar }: { buscar?: typeof fetch }) {
  return <ProvedorDoMotor buscar={buscar}><Conteudo /></ProvedorDoMotor>;
}
