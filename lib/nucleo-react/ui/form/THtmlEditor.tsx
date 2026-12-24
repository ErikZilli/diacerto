// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Editor de texto com formatação. Usa a edição do próprio navegador; todo HTML que entra ou sai passa por limparHtml.
import { useEffect, useRef, useState, type ClipboardEvent, type CSSProperties, type FormEvent, type KeyboardEvent } from 'react';
import type { No } from '../../engine/contrato.ts';
import { limparHtml } from '../../util/html.ts';
import { urlSegura } from '../../util/url.ts';
import { TIcon } from '../base/TIcon.tsx';
import { lerFormato, MARCAVEIS, type Formato } from './formatoDoTexto.ts';
import { CaixaDoCampo, medida, texto, useCampo } from './TField.tsx';
import { _t } from '../../util/idioma.ts';

type Botao = [comando: string, rotulo: string, icone: string];
const HISTORIA: Botao[] = [['undo', 'Desfazer', 'fas:rotate-left'], ['redo', 'Refazer', 'fas:rotate-right']];
const LETRA: Botao[] = [['bold', 'Negrito', 'fas:bold'], ['italic', 'Itálico', 'fas:italic'], ['underline', 'Sublinhado', 'fas:underline'], ['strikeThrough', 'Riscado', 'fas:strikethrough'], ['removeFormat', 'Tirar formatação', 'fas:eraser']];
const PARAGRAFO: Botao[] = [
  ['insertUnorderedList', 'Lista', 'fas:list-ul'], ['insertOrderedList', 'Lista numerada', 'fas:list-ol'],
  ['justifyLeft', 'Alinhar à esquerda', 'fas:align-left'], ['justifyCenter', 'Centralizar', 'fas:align-center'], ['justifyRight', 'Alinhar à direita', 'fas:align-right'], ['justifyFull', 'Justificar', 'fas:align-justify'],
];
// As mesmas listas da origem (summernote).
const FONTES = ['Arial', 'Arial Black', 'Comic Sans MS', 'Courier New', 'Helvetica', 'Impact', 'Tahoma', 'Times New Roman', 'Verdana'];
const TAMANHOS = [8, 9, 10, 11, 12, 14, 18, 24, 36, 48, 64, 82, 150];
const ALTURAS = ['1.0', '1.2', '1.4', '1.5', '1.6', '1.8', '2.0', '3.0'];
const CORES = ['#000000', '#424242', '#737373', '#9c9c94', '#cecece', '#ffffff', '#c0353f', '#e76300', '#ffc63d', '#1d7f50', '#087990', '#2b6cd0', '#5b3cc4', '#a54a7b', '#f7c6ce', '#ffe7ce', '#ffefc6', '#d6efd6', '#cedee7', '#d6d6e7'];
const VAZIO = '\u200b'; // segura o cursor dentro de um trecho ainda sem texto. Não é gravado
const BLOCOS = 'p, h1, h2, h3, h4, li, blockquote, pre, td, th, div';
const MAIOR_LADO = 1200; // px. Foto de celular inteira passaria do limite do texto
const ler = (v: unknown) => limparHtml(texto(v));

export function THtmlEditor({ no }: { no: No }) {
  const p = (no.props ?? {}) as { height?: string | number; max_length?: number; max_bytes?: number; toolbar?: boolean };
  const area = useRef<HTMLDivElement>(null);
  const emitido = useRef<string | null>(null);
  const selecao = useRef<Range | null>(null);
  const [painel, setPainel] = useState<'link' | 'cor' | 'tabela' | null>(null);
  const [link, setLink] = useState('');
  const [grande, setGrande] = useState(false);
  const [codigo, setCodigo] = useState(false);
  const [fonte, setFonte] = useState<string | null>(null);
  const arquivo = useRef<HTMLInputElement>(null);
  const [tamanho, setTamanho] = useState(0);
  const [formato, setFormato] = useState<Formato | null>(null);

  /** A barra mostra o formato de onde está o cursor. Fora do texto, fica como estava, como na origem. */
  const lerBarra = () => {
    const novo = area.current && lerFormato(area.current);
    if (novo) setFormato((antigo) => (JSON.stringify(antigo) === JSON.stringify(novo) ? antigo : novo));
  };
  useEffect(() => {
    document.addEventListener('selectionchange', lerBarra);
    return () => document.removeEventListener('selectionchange', lerBarra);
  }, []);

  /** Lembra onde a pessoa estava, enquanto a seleção ainda é dentro do texto. */
  const lembrarSelecao = () => { const s = getSelection(); if (s?.rangeCount && area.current?.contains(s.anchorNode)) selecao.current = s.getRangeAt(0).cloneRange(); };
  const voltarSelecao = () => {
    lembrarSelecao();
    area.current!.focus();
    const s = getSelection();
    if (!s) return;
    if (selecao.current) { s.removeAllRanges(); s.addRange(selecao.current); } else { s.selectAllChildren(area.current!); s.collapseToEnd(); }
  };
  const comandar = (comando: string, valor?: string) => {
    document.execCommand('styleWithCSS', false, 'false');
    document.execCommand(comando, false, valor);
    emitir();
  };
  /** Fonte e cor saem como style, e não como a marca font. */
  const comandarCss = (comando: string, valor: string) => {
    voltarSelecao();
    document.execCommand('styleWithCSS', false, 'true');
    document.execCommand(comando, false, valor);
    emitir();
  };
  /** O comando do navegador só conhece 7 tamanhos: usa o 7 como marca e troca pelo tamanho em px. */
  const mudarTamanho = (px: string) => {
    voltarSelecao();
    const s = getSelection();
    if (s?.isCollapsed && s.rangeCount) { // sem nada escolhido, vale para o que for digitado daqui em diante
      const trecho = Object.assign(document.createElement('span'), { textContent: VAZIO });
      trecho.style.fontSize = px;
      s.getRangeAt(0).insertNode(trecho);
      s.collapse(trecho.firstChild, 1);
      return;
    }
    document.execCommand('styleWithCSS', false, 'false');
    document.execCommand('fontSize', false, '7');
    const trechos: HTMLElement[] = [];
    for (const f of area.current!.querySelectorAll('font[size="7"]')) {
      const trecho = document.createElement('span');
      trecho.style.fontSize = px;
      for (const dentro of f.querySelectorAll<HTMLElement>('[style*="font-size"]')) dentro.style.fontSize = '';
      trecho.append(...f.childNodes);
      f.replaceWith(trecho);
      trechos.push(trecho);
    }
    if (trechos.length) s?.setBaseAndExtent(trechos[0]!, 0, trechos.at(-1)!, trechos.at(-1)!.childNodes.length); // continua escolhido, para a próxima mudança
    emitir();
  };
  const mudarAltura = (altura: string) => {
    voltarSelecao();
    const blocos = () => {
      const s = getSelection();
      if (!s?.rangeCount) return [];
      return [...area.current!.querySelectorAll<HTMLElement>(BLOCOS)].filter((b) => s.getRangeAt(0).intersectsNode(b) && !b.querySelector(BLOCOS));
    };
    if (!blocos().length) document.execCommand('formatBlock', false, 'p');
    for (const b of blocos()) b.style.lineHeight = altura;
    emitir();
  };
  const porImagem = async (f: File | undefined) => {
    if (!f) return;
    const endereco = await reduzir(f);
    const marca = document.createElement('img');
    marca.alt = f.name;
    marca.src = endereco;
    inserir(marca.outerHTML);
  };
  const porTabela = (linhas: number, colunas: number) => {
    setPainel(null);
    voltarSelecao();
    comandar('insertHTML', `<table><tbody>${`<tr>${'<td><br></td>'.repeat(colunas)}</tr>`.repeat(linhas)}</tbody></table><p><br></p>`);
  };
  const inserir = (conteudo: string) => {
    const el = area.current!;
    voltarSelecao();
    if (document.activeElement === el) { comandar('insertHTML', limparHtml(conteudo)); return; }
    // Com uma janela aberta por cima, o editor não recebe foco e o navegador ignora o comando.
    const onde = selecao.current && el.contains(selecao.current.commonAncestorContainer) ? selecao.current : document.createRange();
    if (onde !== selecao.current) { onde.selectNodeContents(el); onde.collapse(false); }
    onde.deleteContents();
    onde.insertNode(onde.createContextualFragment(limparHtml(conteudo)));
    onde.collapse(false);
    selecao.current = onde;
    emitir();
  };
  const c = useCampo(no, { ler, extras: { inserir } });
  const emitir = () => {
    const el = area.current!;
    const vazio = !el.textContent?.trim() && !el.querySelector('img, hr, table');
    emitido.current = vazio ? '' : limparHtml(el.innerHTML).replaceAll(VAZIO, '');
    setTamanho(el.textContent?.length ?? 0);
    c.mudar(emitido.current);
    lerBarra();
  };

  // Só reescreve quando o valor veio de fora: reescrever durante a digitação perderia o cursor.
  useEffect(() => {
    if (emitido.current === c.valor || !area.current) return;
    area.current.innerHTML = limparHtml(c.valor);
    emitido.current = c.valor;
    selecao.current = null;
    setFormato(null);
    setTamanho(area.current.textContent?.length ?? 0);
  }, [c.valor]);

  const cabe = (mais: number) => !p.max_length || (area.current?.textContent?.length ?? 0) - (getSelection()?.toString().length ?? 0) + mais <= p.max_length;
  const antes = (e: FormEvent<HTMLDivElement>) => { if (!cabe((e.nativeEvent as InputEvent).data?.length ?? 0)) e.preventDefault(); };
  const colar = (e: ClipboardEvent) => {
    e.preventDefault();
    const [html, puro] = [e.clipboardData.getData('text/html'), e.clipboardData.getData('text/plain')];
    if (!cabe(puro.length)) return;
    comandar(html ? 'insertHTML' : 'insertText', html ? limparHtml(html) : puro);
  };
  const bytes = p.max_bytes ? new TextEncoder().encode(c.valor).length : 0;
  const passou = !!p.max_bytes && bytes > p.max_bytes;
  const criarLink = () => {
    const alvo = link.trim();
    const url = urlSegura(/^([a-z][a-z\d+.-]*:|\/|#)/i.test(alvo) ? alvo : alvo && `https://${alvo}`);
    setPainel(null);
    voltarSelecao();
    if (url) comandar(getSelection()?.isCollapsed ? 'insertHTML' : 'createLink', getSelection()?.isCollapsed ? limparHtml(`<a href="${url.replace(/"/g, '%22')}">${alvo.replace(/</g, '&lt;')}</a>`) : url);
  };

  const cabeInteiro = (html: string) => !p.max_length || (new DOMParser().parseFromString(html, 'text/html').body.textContent?.length ?? 0) <= p.max_length;
  const botao = ([comando, rotulo, icone]: Botao) => <button key={comando} type="button" title={_t(rotulo)} aria-label={_t(rotulo)} aria-pressed={MARCAVEIS.has(comando) ? !!formato?.ligados.includes(comando) : undefined} onClick={() => { voltarSelecao(); comandar(comando); }}><TIcon icone={icone} /></button>;
  const abrir = (qual: NonNullable<typeof painel>, rotulo: string, icone: string) => <button type="button" title={rotulo} aria-label={rotulo} aria-expanded={painel === qual} onClick={() => { setLink(''); setPainel(painel === qual ? null : qual); }}><TIcon icone={icone} /></button>;

  return (
    <CaixaDoCampo {...c}>
      <div className={`editor entrada ${c.travado ? 'travado' : ''} ${grande ? 'tela-cheia' : ''}`} onKeyDown={(e) => { if (grande && e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); setGrande(false); } }}>
        {p.toolbar !== false && !c.travado && (
          <div className="editor-barra" role="toolbar" aria-label={_t('Formatação')} onMouseDown={(e) => { if (!(e.target as HTMLElement).closest('select, input')) e.preventDefault(); }}>
            {!codigo && (
              <>
                {HISTORIA.map(botao)}
                <Escolher rotulo={_t('Estilo do texto')} titulo={_t('Estilo')} atual={formato?.estilo} itens={[['p', _t('Texto')], ['h2', _t('Título')], ['h3', _t('Subtítulo')], ['blockquote', _t('Citação')], ['pre', _t('Código')]]} aoEscolher={(v) => { voltarSelecao(); comandar('formatBlock', v); }} />
                {LETRA.map(botao)}
                <Escolher rotulo={_t('Fonte')} atual={formato?.fonte} itens={FONTES.map((f) => [f, f, { fontFamily: f }])} aoEscolher={(v) => comandarCss('fontName', v)} />
                <Escolher rotulo={_t('Tamanho')} atual={formato?.tamanho} itens={TAMANHOS.map((t) => [`${t}px`, String(t)])} aoEscolher={mudarTamanho} />
                {abrir('cor', _t('Cor'), 'fas:palette')}
                {PARAGRAFO.map(botao)}
                <Escolher rotulo={_t('Altura da linha')} titulo={_t('Altura')} atual={formato?.altura} itens={ALTURAS.map((a) => [a, a])} aoEscolher={mudarAltura} />
                {abrir('tabela', _t('Tabela'), 'fas:table')}
                {abrir('link', _t('Link'), 'fas:link')}
                <button type="button" title={_t('Imagem')} aria-label={_t('Imagem')} onClick={() => arquivo.current!.click()}><TIcon icone="far:image" /></button>
                <input ref={arquivo} type="file" hidden accept="image/png,image/jpeg,image/gif,image/webp" onChange={(e) => { void porImagem(e.target.files?.[0]); e.target.value = ''; }} />
                {botao(['insertHorizontalRule', 'Linha horizontal', 'fas:minus'])}
              </>
            )}
            <button type="button" title={_t('Tela cheia')} aria-label={_t('Tela cheia')} aria-pressed={grande} onClick={() => setGrande(!grande)}><TIcon icone={grande ? 'fas:compress' : 'fas:expand'} /></button>
            <button type="button" title={_t('Ver o HTML')} aria-label={_t('Ver o HTML')} aria-pressed={codigo} onClick={() => { setCodigo(!codigo); setPainel(null); }}><TIcon icone="fas:code" /></button>
            {!codigo && painel === 'link' && (
              <span className="junto editor-painel">
                <input className="entrada" autoFocus aria-label={_t('Endereço do link')} placeholder="https://" value={link} onChange={(e) => setLink(e.target.value)}
                  onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); criarLink(); } if (e.key === 'Escape') { e.preventDefault(); setPainel(null); } }} />
                <button type="button" className="botao" onClick={criarLink}>{_t('Aplicar')}</button>
              </span>
            )}
            {!codigo && painel === 'cor' && (
              <span className="editor-painel editor-cores">
                {([['foreColor', _t('Cor do texto'), '#000000'], ['hiliteColor', _t('Cor do fundo'), 'transparent']] as const).map(([comando, rotulo, limpa]) => (
                  <span key={comando} role="group" aria-label={rotulo}>
                    <small>{rotulo}</small>
                    {CORES.map((cor) => <button key={cor} type="button" aria-label={cor} title={cor} style={{ background: cor }} onClick={() => comandarCss(comando, cor)} />)}
                    <input type="color" aria-label={`${rotulo}: ${_t('outra')}`} title={_t('outra')} onChange={(e) => comandarCss(comando, e.target.value)} />
                    {comando === 'hiliteColor' && <button type="button" className="sem-cor" onClick={() => comandarCss(comando, limpa)}>{_t('Sem cor')}</button>}
                  </span>
                ))}
              </span>
            )}
            {!codigo && painel === 'tabela' && <TamanhoDaTabela aoEscolher={porTabela} />}
          </div>
        )}
        {codigo && <textarea className="editor-codigo" aria-label="HTML" spellCheck={false} style={{ height: medida(p.height) }} value={fonte ?? c.valor} onChange={(e) => setFonte(e.target.value)}
          onBlur={(e) => { const limpo = limparHtml(e.target.value); setFonte(null); if (cabeInteiro(limpo)) c.mudar(limpo); }} />}
        <div ref={area} id={c.id} hidden={codigo} role="textbox" aria-multiline="true" className="editor-area" contentEditable={!c.travado} suppressContentEditableWarning style={{ height: medida(p.height) }}
          {...c.aria} aria-label={c.rotulo} aria-disabled={c.travado || undefined} data-placeholder={c.valor ? undefined : c.p.placeholder}
          onInput={emitir} onKeyUp={lerBarra} onBeforeInput={antes} onPaste={colar} onDrop={(e) => e.preventDefault()}
          onBlur={lembrarSelecao} />
        {passou && <small className="editor-conta editor-passou" role="alert">{_t('Texto grande demais: ^1 KB. O limite é de ^2 KB, contando as imagens.', Math.ceil(bytes / 1024), Math.floor(p.max_bytes! / 1024))}</small>}
        {!!p.max_length && <small className="editor-conta">{_t('^1 de ^2', tamanho, p.max_length)}</small>}
      </div>
    </CaixaDoCampo>
  );
}

/** Lista da barra: mostra o valor de onde está o cursor, ou o nome dela quando não há um só. */
function Escolher({ rotulo, titulo = rotulo, atual = '', itens, aoEscolher }: { rotulo: string; titulo?: string; atual?: string; itens: [valor: string, texto: string, estilo?: CSSProperties][]; aoEscolher: (v: string) => void }) {
  const valor = itens.find(([v]) => v.toLowerCase() === atual.toLowerCase())?.[0] ?? atual;
  return (
    <select aria-label={rotulo} title={rotulo} value={valor} onChange={(e) => aoEscolher(e.target.value)}>
      <option value="" hidden>{titulo}</option>
      {valor && !itens.some(([v]) => v === valor) && <option value={valor} hidden>{valor.replace(/px$| Variable$/, '')}</option>}
      {itens.map(([v, t, style]) => <option key={v} value={v} style={style}>{t}</option>)}
    </select>
  );
}

const LADO = 10; // quadrados por lado, como na origem

/** Quadro para escolher linhas e colunas com o mouse ou com as setas. */
function TamanhoDaTabela({ aoEscolher }: { aoEscolher: (linhas: number, colunas: number) => void }) {
  const [[l, c], setTamanho] = useState([3, 3]);
  const teclar = (e: KeyboardEvent) => {
    const passo = { ArrowUp: [-1, 0], ArrowDown: [1, 0], ArrowLeft: [0, -1], ArrowRight: [0, 1] }[e.key];
    if (!passo) return;
    e.preventDefault();
    const dentro = (n: number) => Math.max(1, Math.min(LADO, n));
    setTamanho([dentro(l! + passo[0]!), dentro(c! + passo[1]!)]);
  };
  const nome = _t('Tabela de ^1 linhas e ^2 colunas', l, c);
  return (
    <span className="editor-painel editor-tabela">
      <button type="button" aria-label={nome} onKeyDown={teclar} onClick={() => aoEscolher(l!, c!)}>
        {Array.from({ length: LADO * LADO }, (_, i) => { const [li, co] = [Math.floor(i / LADO) + 1, i % LADO + 1]; return <i key={i} data-dentro={(li <= l! && co <= c!) || undefined} onMouseEnter={() => setTamanho([li, co])} />; })}
      </button>
      <small aria-live="polite">{nome}</small>
    </span>
  );
}

/** A imagem vai dentro do texto. As grandes diminuem antes, para caber no limite. */
async function reduzir(f: File): Promise<string> {
  const inteira = await new Promise<string>((certo) => { const l = new FileReader(); l.onload = () => certo(String(l.result)); l.readAsDataURL(f); });
  if (f.type === 'image/gif' || f.size < 200 * 1024) return inteira; // o GIF perderia a animação
  try {
    const img = await createImageBitmap(f);
    const escala = Math.min(1, MAIOR_LADO / Math.max(img.width, img.height));
    const tela = Object.assign(document.createElement('canvas'), { width: Math.round(img.width * escala), height: Math.round(img.height * escala) });
    tela.getContext('2d')!.drawImage(img, 0, 0, tela.width, tela.height);
    const menor = tela.toDataURL('image/webp', 0.85);
    return menor.length < inteira.length ? menor : inteira;
  } catch { return inteira; }
}
