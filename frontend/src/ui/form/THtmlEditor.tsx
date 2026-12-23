// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
// Editor de texto com formatação. Usa a edição do próprio navegador; todo HTML que entra ou sai passa por limparHtml.
import { useEffect, useRef, useState, type ClipboardEvent, type FormEvent } from 'react';
import type { No } from '../../engine/contrato.ts';
import { limparHtml } from '../../util/html.ts';
import { urlSegura } from '../../util/url.ts';
import { TIcon } from '../base/TIcon.tsx';
import { CaixaDoCampo, medida, texto, useCampo } from './TField.tsx';
import { _t } from '../../util/idioma.ts';

const BOTOES: [comando: string, rotulo: string, icone: string][] = [
  ['bold', 'Negrito', 'fas:bold'], ['italic', 'Itálico', 'fas:italic'], ['underline', 'Sublinhado', 'fas:underline'], ['strikeThrough', 'Riscado', 'fas:strikethrough'],
  ['insertUnorderedList', 'Lista', 'fas:list-ul'], ['insertOrderedList', 'Lista numerada', 'fas:list-ol'],
  ['justifyLeft', 'Alinhar à esquerda', 'fas:align-left'], ['justifyCenter', 'Centralizar', 'fas:align-center'], ['justifyRight', 'Alinhar à direita', 'fas:align-right'],
  ['removeFormat', 'Tirar formatação', 'fas:eraser'], ['undo', 'Desfazer', 'fas:rotate-left'], ['redo', 'Refazer', 'fas:rotate-right'],
];
const ler = (v: unknown) => limparHtml(texto(v));

export function THtmlEditor({ no }: { no: No }) {
  const p = (no.props ?? {}) as { height?: string | number; max_length?: number; max_bytes?: number; toolbar?: boolean };
  const area = useRef<HTMLDivElement>(null);
  const emitido = useRef<string | null>(null);
  const selecao = useRef<Range | null>(null);
  const [link, setLink] = useState<string | null>(null);
  const [tamanho, setTamanho] = useState(0);

  const voltarSelecao = () => {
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
    emitido.current = vazio ? '' : limparHtml(el.innerHTML);
    setTamanho(el.textContent?.length ?? 0);
    c.mudar(emitido.current);
  };

  // Só reescreve quando o valor veio de fora: reescrever durante a digitação perderia o cursor.
  useEffect(() => {
    if (emitido.current === c.valor || !area.current) return;
    area.current.innerHTML = limparHtml(c.valor);
    emitido.current = c.valor;
    selecao.current = null;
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
    const alvo = link?.trim() ?? '';
    const url = urlSegura(/^([a-z][a-z\d+.-]*:|\/|#)/i.test(alvo) ? alvo : alvo && `https://${alvo}`);
    setLink(null);
    voltarSelecao();
    if (url) comandar(getSelection()?.isCollapsed ? 'insertHTML' : 'createLink', getSelection()?.isCollapsed ? limparHtml(`<a href="${url.replace(/"/g, '%22')}">${alvo.replace(/</g, '&lt;')}</a>`) : url);
  };

  return (
    <CaixaDoCampo {...c}>
      <div className={`editor entrada ${c.travado ? 'travado' : ''}`}>
        {p.toolbar !== false && !c.travado && (
          <div className="editor-barra" role="toolbar" aria-label={_t('Formatação')} onMouseDown={(e) => { if (!(e.target as HTMLElement).closest('select, input')) e.preventDefault(); }}>
            <select aria-label={_t('Estilo do texto')} value="" onChange={(e) => { const v = e.target.value; voltarSelecao(); comandar('formatBlock', v); }}>
              <option value="" hidden>{_t('Estilo')}</option><option value="p">{_t('Texto')}</option><option value="h2">{_t('Título')}</option><option value="h3">{_t('Subtítulo')}</option><option value="blockquote">{_t('Citação')}</option><option value="pre">{_t('Código')}</option>
            </select>
            {BOTOES.map(([comando, rotulo, icone]) => <button key={comando} type="button" title={_t(rotulo)} aria-label={_t(rotulo)} onClick={() => { voltarSelecao(); comandar(comando); }}><TIcon icone={icone} /></button>)}
            <button type="button" title={_t('Link')} aria-label={_t('Link')} aria-expanded={link !== null} onClick={() => setLink(link === null ? '' : null)}><TIcon icone="fas:link" /></button>
            {link !== null && (
              <span className="junto editor-link">
                <input className="entrada" autoFocus aria-label={_t('Endereço do link')} placeholder="https://" value={link} onChange={(e) => setLink(e.target.value)}
                  onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); criarLink(); } if (e.key === 'Escape') { e.preventDefault(); setLink(null); } }} />
                <button type="button" className="botao" onClick={criarLink}>{_t('Aplicar')}</button>
              </span>
            )}
          </div>
        )}
        <div ref={area} id={c.id} role="textbox" aria-multiline="true" className="editor-area" contentEditable={!c.travado} suppressContentEditableWarning style={{ height: medida(p.height) }}
          {...c.aria} aria-label={c.rotulo} aria-disabled={c.travado || undefined} data-placeholder={c.valor ? undefined : c.p.placeholder}
          onInput={emitir} onBeforeInput={antes} onPaste={colar} onDrop={(e) => e.preventDefault()}
          onBlur={() => { const s = getSelection(); if (s?.rangeCount && area.current?.contains(s.anchorNode)) selecao.current = s.getRangeAt(0).cloneRange(); }} />
        {passou && <small className="editor-conta editor-passou" role="alert">{_t('Texto grande demais: ^1 KB. O limite é de ^2 KB, contando as imagens.', Math.ceil(bytes / 1024), Math.floor(p.max_bytes! / 1024))}</small>}
        {!!p.max_length && <small className="editor-conta">{_t('^1 de ^2', tamanho, p.max_length)}</small>}
      </div>
    </CaixaDoCampo>
  );
}
