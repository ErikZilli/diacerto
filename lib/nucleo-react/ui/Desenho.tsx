// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Renderizador: escolhe o componente React pelo nome da classe que veio do servidor.
import { Fragment, type ComponentType } from 'react';
import type { Filho, No } from '../engine/contrato.ts';

export type Componente = ComponentType<{ no: No }>;
const registro = new Map<string, Componente>();

export function registrarComponentes(mapa: Record<string, Componente>): void {
  for (const [tipo, componente] of Object.entries(mapa)) registro.set(tipo, componente);
}

export function Desenho({ no }: { no: No }) {
  const Escolhido = registro.get(no.type);
  if (!Escolhido) return <span className="tipo-desconhecido">Componente {no.type} ainda não existe no React.</span>;
  return <Escolhido no={no} />;
}

export function Filhos({ nos }: { nos?: Filho[] | null }) {
  return nos?.map((filho, i) => (
    <Fragment key={(typeof filho === 'object' && filho?.id) || i}>
      {typeof filho === 'object' && filho ? <Desenho no={filho} /> : filho}
    </Fragment>
  ));
}
