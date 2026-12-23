// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Itens de TCombo e TSelect: chave que começa com >>> abre um grupo, e com ### é opção travada.
import type { ItemDeCombo } from '../../engine/contrato.ts';

export const ehGrupo = ([k]: ItemDeCombo) => String(k).startsWith('>>>');
export const daParaEscolher = (item: ItemDeCombo) => !ehGrupo(item) && !String(item[0]).startsWith('###');
/** O que o navegador mostra quando não há opção vazia. */
export const primeiraEscolha = (itens: ItemDeCombo[] | undefined) => { const [k = ''] = itens?.find(daParaEscolher) ?? []; return String(k); };

/** Fica com os itens que servem e com os grupos que ainda têm algum. */
export function filtrarComGrupos(itens: ItemDeCombo[], serve: (rotulo: string) => boolean): ItemDeCombo[] {
  let grupo: ItemDeCombo | null = null;
  return itens.flatMap((item) => {
    if (ehGrupo(item)) { grupo = item; return []; }
    if (!serve(item[1])) return [];
    const saida = grupo ? [grupo, item] : [item];
    grupo = null;
    return saida;
  });
}

export function Opcoes({ itens }: { itens: ItemDeCombo[] }) {
  const opcao = (item: ItemDeCombo) => <option key={item[0]} value={String(item[0])} disabled={!daParaEscolher(item)}>{item[1]}</option>;
  const inicio = itens.findIndex(ehGrupo);
  const grupos: { titulo: ItemDeCombo; itens: ItemDeCombo[] }[] = [];
  for (const item of inicio < 0 ? [] : itens.slice(inicio)) {
    if (ehGrupo(item)) grupos.push({ titulo: item, itens: [] });
    else grupos.at(-1)!.itens.push(item);
  }
  return (
    <>
      {(inicio < 0 ? itens : itens.slice(0, inicio)).map(opcao)}
      {grupos.map((g) => <optgroup key={g.titulo[0]} label={g.titulo[1]}>{g.itens.map(opcao)}</optgroup>)}
    </>
  );
}
