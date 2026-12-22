# Frontend do Núcleo

React + TypeScript + Vite. Desenha a árvore JSON que o servidor devolve, conforme o [contrato](../docs/framework/contrato-json.md).

```bash
npm install
npm run dev        # http://127.0.0.1:5180, com servidor falso em mock/
npm test           # Vitest
npm run e2e        # Playwright: lista + formulário
npm run prints     # atualiza design/prints-nucleo (com o dev ligado)
```

Para usar o backend de verdade: `NUCLEO_BACKEND=http://127.0.0.1:8000 npm run dev`.

| Pasta | O que tem |
|---|---|
| `src/engine` | Contrato em tipos, cliente do `/engine`, motor de ações e comandos, funções registradas |
| `src/ui` | Um componente por classe da origem, nas mesmas pastas (`form`, `datagrid`, `container`, `dialog`, `wrapper`) |
| `src/casca` | Menu, barra, trilha e rodapé |
| `mock` | Servidor falso, com o exemplo de assinantes |

Componente novo: criar o arquivo em `src/ui/<pacote>/`, com teste, e ligar o nome em `src/ui/registro.ts`.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença em [`LICENSE-ORIGEM`](../LICENSE-ORIGEM).
