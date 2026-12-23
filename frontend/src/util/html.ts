import DOMPurify from 'dompurify';
import { estiloDoHtml } from './estilo.ts';

const TAGS = 'a b blockquote br code div em h1 h2 h3 h4 hr i img li ol p pre s span strike strong sub sup table tbody td th thead tr u ul'.split(' ');

DOMPurify.addHook('uponSanitizeAttribute', (_, a) => {
  if (a.attrName !== 'style') return;
  a.attrValue = estiloDoHtml(a.attrValue).map(([nome, valor]) => `${nome}: ${valor}`).join('; ');
  a.keepAttr = !!a.attrValue;
});

/** Único caminho de HTML vindo do servidor ou colado pela pessoa: lista permitida, sem evento nem script, e do style só letra, cor e alinhamento. */
export const limparHtml = (html: string): string =>
  DOMPurify.sanitize(html, { ALLOWED_TAGS: TAGS, ALLOWED_ATTR: ['href', 'src', 'alt', 'title', 'align', 'colspan', 'rowspan', 'style'], ALLOW_DATA_ATTR: false, ALLOW_ARIA_ATTR: false });
