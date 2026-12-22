// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
// TTextDisplay, TActionLink, THyperLink, TImage, TMiniLoader, TProgressBar e TExceptionView.
import { useState } from 'react';
import type { Acao, No } from '../../engine/contrato.ts';
import { chamarFuncao } from '../../engine/funcoes.ts';
import { corSegura, estiloDoTexto, type PropsDeTexto } from '../../util/estilo.ts';
import { urlDeImagem, urlSegura } from '../../util/url.ts';
import { LinkDeAcao } from '../base/LinkDeAcao.tsx';
import { TIcon } from '../base/TIcon.tsx';
import { medida } from '../form/TField.tsx';

export function TTextDisplay({ no }: { no: No }) {
  const p = (no.props ?? {}) as PropsDeTexto & { toggle_visibility?: boolean };
  const [visivel, setVisivel] = useState(!p.toggle_visibility);
  return (
    <span id={no.id} className="texto-solto">
      {visivel ? <span style={estiloDoTexto(p)}>{p.value}</span> : <span aria-hidden="true">••••••</span>}
      {p.toggle_visibility && (
        <button type="button" aria-label={visivel ? 'Esconder valor' : 'Mostrar valor'} title={visivel ? 'Esconder valor' : 'Mostrar valor'} onClick={() => setVisivel(!visivel)}>
          <TIcon icone={visivel ? 'far:eye-slash' : 'far:eye'} />
        </button>
      )}
    </span>
  );
}

export function TActionLink({ no }: { no: No }) {
  const p = (no.props ?? {}) as PropsDeTexto & { action?: Acao | null; icon?: string; class?: string; function?: string };
  const miolo = <><TIcon icone={p.icon} />{p.value}</>;
  const comum = { id: no.id, className: `link ${/\bbtn/.test(p.class ?? '') ? 'botao' : ''} ${p.class ?? ''}`, style: estiloDoTexto(p) };
  if (p.function) return <button type="button" {...comum} onClick={() => chamarFuncao(p.function!)}>{miolo}</button>;
  return p.action ? <LinkDeAcao acao={p.action} {...comum}>{miolo}</LinkDeAcao> : <span {...comum}>{miolo}</span>;
}

export function THyperLink({ no }: { no: No }) {
  const p = (no.props ?? {}) as PropsDeTexto & { href?: string; icon?: string };
  const url = urlSegura(p.href);
  const miolo = <><TIcon icone={p.icon} />{p.value}</>;
  return url
    ? <a id={no.id} className="link" style={estiloDoTexto(p)} href={url} target="_blank" rel="noopener noreferrer">{miolo}</a>
    : <span id={no.id} style={estiloDoTexto(p)}>{miolo}</span>;
}

export function TImage({ no }: { no: No }) {
  const p = (no.props ?? {}) as { icon?: string; src?: string; alt?: string; width?: string | number; height?: string | number };
  if (p.icon) return <TIcon icone={p.icon} />;
  const url = urlDeImagem(p.src);
  return url ? <img id={no.id} className="imagem" src={url} alt={p.alt ?? ''} style={{ width: medida(p.width), height: medida(p.height) }} /> : null;
}

export function TMiniLoader({ no }: { no: No }) {
  const p = (no.props ?? {}) as { size?: string | number; color?: string };
  const lado = medida(p.size) ?? '12px';
  return <span id={no.id} className="tres-pontos" role="status" aria-label="Carregando">{[0, 1, 2].map((i) => <i key={i} style={{ width: lado, height: lado, backgroundColor: corSegura(p.color) }} />)}</span>;
}

export function TProgressBar({ no }: { no: No }) {
  const p = (no.props ?? {}) as { value?: number | string; mask?: string; class?: string; label?: string };
  const valor = Math.max(0, Math.min(100, Number(p.value) || 0));
  const texto = (p.mask ?? '{value}%').replaceAll('{value}', String(p.value ?? 0));
  return (
    <div id={no.id} className="progresso">
      <div role="progressbar" aria-label={p.label ?? 'Progresso'} aria-valuemin={0} aria-valuemax={100} aria-valuenow={valor} aria-valuetext={texto} className={`progresso-trilho ${p.class ?? ''}`}>
        <i style={{ width: `${valor}%` }} />
      </div>
      <span>{texto}</span>
    </div>
  );
}

export function TExceptionView({ no }: { no: No }) {
  const p = (no.props ?? {}) as { message?: string; trace?: { file?: string; line?: number; call?: string }[] };
  return (
    <div id={no.id} className="falha" role="alert">
      <p className="multilinha"><TIcon icone="fas:circle-exclamation red" /><strong>{p.message}</strong></p>
      {!!p.trace?.length && (
        <details>
          <summary>Caminho do erro</summary>
          <ol>{p.trace.map((t, i) => <li key={i}><code>{t.call}</code><small>{t.file}{t.line ? `, linha ${t.line}` : ''}</small></li>)}</ol>
        </details>
      )}
    </div>
  );
}
