import DOMPurify from 'dompurify';

const TAGS = 'a b blockquote br code div em h1 h2 h3 h4 hr i img li ol p pre s span strike strong sub sup table tbody td th thead tr u ul'.split(' ');

/** Único caminho de HTML vindo do servidor ou colado pela pessoa: lista permitida, sem style, evento ou script. */
export const limparHtml = (html: string): string =>
  DOMPurify.sanitize(html, { ALLOWED_TAGS: TAGS, ALLOWED_ATTR: ['href', 'src', 'alt', 'title', 'align', 'colspan', 'rowspan'], ALLOW_DATA_ATTR: false, ALLOW_ARIA_ATTR: false });
