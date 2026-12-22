/** Devolve a URL só quando ela é relativa ou usa protocolo conhecido. Barra javascript:, data: e parecidos. */
export function urlSegura(url: string | null | undefined): string | undefined {
  if (!url) return undefined;
  // O navegador ignora espaço e controle no meio do protocolo, então a checagem ignora também.
  const limpa = url.replace(/[\u0000-\u0020]/g, '');
  const protocolo = /^([a-z][a-z\d+.-]*):/i.exec(limpa)?.[1]?.toLowerCase();
  return !protocolo || ['http', 'https', 'mailto', 'tel'].includes(protocolo) ? url : undefined;
}
