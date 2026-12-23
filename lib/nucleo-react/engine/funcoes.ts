// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
// Funções que o servidor pode chamar pelo nome (TScript). Nunca executa texto vindo do servidor.

type Funcao = (...args: unknown[]) => void;
const funcoes = new Map<string, Funcao>();

export function registrarFuncao(nome: string, funcao: Funcao): void {
  funcoes.set(nome, funcao);
}

export function chamarFuncao(nome: string, args: unknown[] = []): void {
  const funcao = funcoes.get(nome);
  if (funcao) funcao(...args);
  else console.warn(`TScript: a função "${nome}" não está registrada.`);
}
