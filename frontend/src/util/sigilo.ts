// Que nomes guardam segredo: as mesmas regras do servidor. O `sigilo.json` é gerado a partir de
// `nucleo/core/sigilo.py`, e o `tests/test_sigilo.py` falha se os dois ficarem diferentes.
import regras from './sigilo.json';

const SECRETO = new RegExp(regras.secreto, 'i');
const COLADO = new RegExp(regras.colado, 'i');

export function nomeSecreto(nome: string): boolean {
  const limpo = nome.normalize('NFKD').replace(/[^\0-\x7f]/g, '');
  if (COLADO.test(limpo.replace(/[^a-zA-Z]/g, ''))) return true;
  // `cardNumber` vira `card_Number`, como no servidor
  return SECRETO.test(limpo.replace(/([a-z0-9])(?=[A-Z])/g, '$1_').replace(/([A-Z])(?=[A-Z][a-z])/g, '$1_'));
}

/** Troca por pontos tudo que tem nome de segredo, em qualquer nível, como o log de requisições faz. */
export function semSegredo(valor: unknown, nome = ''): unknown {
  // `key` com um número é o registro que a tela abriu
  if (valor && nomeSecreto(nome) && !(nome === 'key' && /^\d+$/.test(String(valor)))) return '•••';
  if (Array.isArray(valor)) return valor.map((v) => semSegredo(v));
  if (valor && typeof valor === 'object') return Object.fromEntries(Object.entries(valor).map(([k, v]) => [k, semSegredo(v, k)]));
  if (typeof valor === 'string' && /^\s*[{[]/.test(valor)) { // JSON dentro de texto
    try { return JSON.stringify(semSegredo(JSON.parse(valor))); } catch { return valor; }
  }
  return valor;
}
