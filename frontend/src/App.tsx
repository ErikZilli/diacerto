import { Component, useEffect, useRef, type ReactNode } from 'react';
import { Casca, Trilha } from './casca/Casca.tsx';
import { ProvedorDoMotor, useMotor } from './engine/Motor.tsx';
import { Desenho } from './ui/Desenho.tsx';
import { Despejos } from './ui/dialog/Despejos.tsx';
import { Dialogos } from './ui/dialog/Dialogos.tsx';
import { Avisos } from './ui/dialog/TToast.tsx';
import './ui/registro.ts';

/** Uma página com JSON inválido não pode derrubar o menu. */
class Protecao extends Component<{ children: ReactNode }, { erro: boolean }> {
  override state = { erro: false };
  static getDerivedStateFromError() { return { erro: true }; }
  override render() {
    return this.state.erro ? <p className="cartao cartao-corpo" role="alert">Não deu para desenhar esta tela. Volte ou escolha outra no menu.</p> : this.props.children;
  }
}

function Conteudo() {
  const { pagina, casca, ocupado } = useMotor();
  const main = useRef<HTMLElement>(null);
  const anterior = useRef<{ classe: string; foco: string } | null>(null);
  const classe = pagina?.class;
  const comCasca = !!casca && pagina?.layout !== 'blank';

  // Mesma tela recarregada: devolve o foco ao campo em que a pessoa estava. Tela nova: começa do topo.
  useEffect(() => {
    if (!classe) return;
    const antes = anterior.current;
    if (antes?.classe === classe) { if (antes.foco) document.getElementById(antes.foco)?.focus(); }
    else if (antes) { window.scrollTo(0, 0); main.current?.focus(); }
    anterior.current = { classe, foco: '' };
  }, [pagina?.chave, classe]);

  useEffect(() => { if (pagina) document.title = [pagina.title, casca?.app.name].filter(Boolean).join(' | '); }, [pagina, casca]);

  const conteudo = (
    <main ref={main} tabIndex={-1} aria-busy={ocupado} className={comCasca ? '' : 'solta'}
      onFocus={(e) => { if (anterior.current) anterior.current.foco = (e.target as HTMLElement).id; }}>
      {pagina && comCasca && <Trilha casca={casca} />}
      {pagina && <Protecao key={pagina.chave}><Desenho no={pagina.tree} /></Protecao>}
    </main>
  );
  return (
    <>
      <div className="carregando" hidden={!ocupado} />
      {comCasca ? <Casca casca={casca}>{conteudo}</Casca> : conteudo}
      <Dialogos /><Avisos /><Despejos />
    </>
  );
}

export function App({ buscar }: { buscar?: typeof fetch }) {
  return <ProvedorDoMotor buscar={buscar}><Conteudo /></ProvedorDoMotor>;
}
