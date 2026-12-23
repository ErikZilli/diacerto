// Servidor falso do engine: faz o papel do Python, seguindo docs/framework/contrato-json.md.
// Serve de exemplo de como uma TPage vira JSON. Dados fictícios.
import { criarExemplos } from './exemplos.ts';
import { criarExemplosDaF4 } from './exemplos-f4.ts';
import type { Acao, Casca, Comando, Erros, Filho, No, Pagina, Resposta } from '../../lib/nucleo-react/engine/contrato.ts';

interface Assinante {
  id: number; nome: string; email: string; fone: string; cadastro: string; plano: string; ciclo: string; pagamento: string;
  proxima: string | null; valor: number; status: string; obs: string;
}
export type Param = Record<string, unknown>;

const PLANOS: Record<string, { nome: string; valor: number }> = {
  essencial: { nome: 'Essencial', valor: 5990 }, completo: { nome: 'Completo', valor: 9990 }, estudio: { nome: 'Estúdio', valor: 17990 },
};
const PAGAMENTOS: Record<string, string> = { pix: 'Pix Automático', cartao: 'Cartão', boleto: 'Boleto' };
const STATUS: Record<string, [string, string]> = {
  ativa: ['Ativa', 'success'], teste: ['Em teste', 'info'], atraso: ['Em atraso', 'warning'], suspensa: ['Suspensa', 'danger'], cancelada: ['Cancelada', 'default'],
};
const LEITURA = new Set(['', 'on_reload', 'on_edit', 'on_view', 'on_show', 'on_clear']);

export const no = (type: string, props: Record<string, unknown> = {}, children?: Filho[]): No => ({ type, props, ...(children && { children }) });
export const acao = (classe: string, method: string, extra: Partial<Acao> = {}): Acao => ({ class: classe, method, params: {}, ...extra });
const opcoes = (mapa: Record<string, string>) => Object.entries(mapa);
const NOMES_PLANOS = Object.fromEntries(Object.entries(PLANOS).map(([k, p]) => [k, p.nome]));
const NOMES_STATUS = Object.fromEntries(Object.entries(STATUS).map(([k, s]) => [k, s[0]]));
const dataBr = (iso: string | null) => (iso ? iso.split('-').reverse().join('/') : '');
const reais = (centavos: number) => (centavos / 100).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
export const txt = (v: unknown) => (v === null || v === undefined ? '' : String(v)).trim();
export const semAcento = (t: string) => t.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();

function semear(): Assinante[] {
  const topo: [string, string, string, string, string, string][] = [
    ['Tatiana Esteves', 'completo', 'mensal', 'pix', '2027-01-22', 'ativa'], ['Júlia Barros', 'essencial', 'mensal', 'boleto', '2027-01-22', 'ativa'],
    ['César Goulart', 'essencial', 'mensal', 'pix', '2026-12-28', 'teste'], ['Karina Werner', 'essencial', 'mensal', 'pix', '2026-12-28', 'teste'],
    ['Gabriela Teixeira', 'estudio', 'anual', 'pix', '2026-12-28', 'teste'], ['Valéria Uchoa', 'essencial', 'anual', 'cartao', '2027-12-19', 'ativa'],
    ['Bianca Uchoa', 'essencial', 'mensal', 'cartao', '2027-01-19', 'ativa'], ['André Medeiros', 'estudio', 'mensal', 'pix', '2026-12-28', 'teste'],
    ['Beatriz Nogueira', 'completo', 'mensal', 'pix', '2026-12-28', 'teste'], ['Wagner Iglesias', 'essencial', 'anual', 'pix', '2027-12-17', 'ativa'],
  ];
  const n1 = 'Ana Bruno Carla Daniel Elisa Fábio Hugo Isabela João Leandro Mariana Nelson Olívia Paulo Sérgio Vitor Yasmin'.split(' ');
  const n2 = 'Albuquerque Cardoso Dias Farias Hoffmann Junqueira Klein Lopes Novaes Pacheco Queiroz Ramos Salvador Vieira Xavier Zanella'.split(' ');
  const planos = Object.keys(PLANOS), meios = ['pix', 'pix', 'cartao', 'boleto'], estados = ['ativa', 'ativa', 'ativa', 'ativa', 'atraso', 'suspensa', 'cancelada'];
  const TOTAL = 603;
  return Array.from({ length: TOTAL }, (_, i) => {
    const id = i + 1;
    const doTopo = topo[TOTAL - id];
    const [nome, plano, ciclo, pagamento, proxima, status] = id === 327
      ? ['Marina Couto', 'completo', 'mensal', 'pix', '2026-12-23', 'ativa'] as const
      : doTopo ?? [`${n1[id % n1.length]} ${n2[(id * 7) % n2.length]}`, planos[id % 3]!, id % 9 ? 'mensal' : 'anual', meios[id % 4]!,
        `2027-01-${String(1 + (id % 28)).padStart(2, '0')}`, estados[id % 7]!] as const;
    return {
      id, nome, plano, ciclo, pagamento, status, proxima: status === 'cancelada' ? null : proxima,
      email: `${semAcento(nome).replace(' ', '.')}@exemplo.com.br`, fone: `(48) 90000-${String(id).padStart(4, '0')}`,
      cadastro: id === 327 ? '2026-05-23' : `2026-${String(1 + (id % 12)).padStart(2, '0')}-${String(1 + (id % 28)).padStart(2, '0')}`,
      valor: PLANOS[plano]!.valor * (ciclo === 'anual' ? 10 : 1), obs: '',
    };
  });
}

const casca: Casca = {
  app: { name: 'Diacerto' },
  company: { name: 'Estúdio Fôlego', subtitle: 'Pilates e ioga online' },
  home: { class: 'AssinanteList' },
  menu: [
    { label: 'Visão geral', icon: 'fas:sliders', items: [
      { label: 'Componentes', icon: 'fas:cubes', action: { class: 'ExemploComponentes' } }, { label: 'Campos', icon: 'fas:keyboard', action: { class: 'ExemploCampos' } },
      { label: 'Listas e arquivos', icon: 'fas:list-check', action: { class: 'ExemploListas' } }, { label: 'Datagrid', icon: 'fas:table', action: { class: 'ExemploGrade' } }, { label: 'Acréscimos', icon: 'fas:puzzle-piece', action: { class: 'ExemploExtras' } },
      { label: 'Recipientes', icon: 'fas:box-open', action: { class: 'ExemploRecipientes' } },
      { label: 'Peças', icon: 'fas:puzzle-piece', action: { class: 'ExemploPecas' } }, { label: 'Quadro e cartões', icon: 'fas:table-columns', action: { class: 'ExemploQuadro' } },
      { label: 'Agenda e Gantt', icon: 'fas:calendar-days', action: { class: 'ExemploAgenda' } }, { label: 'Gráficos', icon: 'fas:chart-line', action: { class: 'ExemploGraficos' } },
    ] },
    { label: 'Cadastros', icon: 'fas:folder-open', items: [
      { label: 'Assinantes', icon: 'fas:users', action: { class: 'AssinanteList' }, related: ['AssinanteForm'] },
    ] },
  ],
  menu_note: 'Demonstração com dados fictícios e servidor simulado.',
  toolbar: [no('TElement', { tag: 'span' }, [
    no('TElement', { tag: 'i', attributes: { class: 'fas fa-clock ico so-grande' } }), ' ', no('TElement', { tag: 'b' }, ['22/12/2026']),
  ])],
  notifications: { count: 2, items: [
    { label: 'Marina Couto', text: 'Cobrança amanhã, R$ 99,90', action: acao('AssinanteForm', 'on_edit', { params: { id: 327 } }) },
    { label: 'Tatiana Esteves', text: 'Assinatura nova', action: acao('AssinanteForm', 'on_edit', { params: { id: 603 } }) },
  ] },
  user: { name: 'Renata Sales', email: 'renata@exemplo.com.br', role: 'Administradora' },
  footer: { left: 'Estúdio Fôlego', right: 'Diacerto, demonstração. Nenhum dinheiro real.' },
};

const COLUNAS: Record<string, (a: Assinante) => string | number> = {
  id: (a) => a.id, nome: (a) => a.nome, plano: (a) => a.plano + a.ciclo, pagamento: (a) => a.pagamento,
  proxima: (a) => a.proxima ?? '', valor: (a) => a.valor, status: (a) => a.status,
};

export function criarServidorFalso() {
  let assinantes = semear();
  // O filtro fica na sessão, como no TStandardList.
  let filtro: Param = {};
  let pedidos = 0;

  const resposta = (r: Partial<Resposta>): Resposta => ({ version: 1, request_id: String(++pedidos).padStart(8, '0'), page: null, commands: [], errors: null, ...r });
  const comandos = (...c: Comando[]) => resposta({ commands: c });
  const erros = (form: string, fields: Erros['fields']) => resposta({ errors: { form, fields } });

  const linha = (...pares: [string, No][]) => ({ kind: 'fields', slots: pares.flatMap(([r, c]) => [[no('TLabel', { value: r })], [c]]) });

  function lista(param: Param, avisos: Comando[] = []): Resposta {
    const ordem = txt(param.order) in COLUNAS ? txt(param.order) : 'id';
    const direcao = param.direction === 'asc' ? 'asc' : param.direction === 'desc' || !param.order ? 'desc' : 'asc';
    const limite = Math.min(50, Math.max(1, Number(param.limit) || 10));
    const f = (k: string) => txt(filtro[k]);
    const achados = assinantes.filter((a) => (!f('nome') || semAcento(a.nome).includes(semAcento(f('nome')))) && (!f('email') || a.email.includes(f('email').toLowerCase()))
      && ['plano', 'status', 'pagamento'].every((k) => !f(k) || a[k as 'plano'] === f(k)));
    const chave = COLUNAS[ordem]!;
    achados.sort((a, b) => {
      const [x, y] = [chave(a), chave(b)];
      return (typeof x === 'number' ? x - (y as number) : x.localeCompare(String(y), 'pt-BR')) * (direcao === 'asc' ? 1 : -1);
    });
    const pagina = Math.min(Math.max(1, Number(param.page) || 1), Math.max(1, Math.ceil(achados.length / limite)));
    const coluna = (name: string, label: string, align: string, auto_hide?: number) => {
      const atual = name === ordem;
      return { name, label, align, auto_hide, sorted: atual ? direcao : null,
        action: acao('AssinanteList', 'on_reload', { params: { order: name, direction: atual && direcao === 'asc' ? 'desc' : 'asc', limit: limite } }) };
    };
    const busca = no('BootstrapFormBuilder', {
      name: 'form_busca_assinante', title: 'Assinantes',
      pages: [{ title: null, rows: [
        linha(['Nome', no('TEntry', { name: 'nome', value: f('nome') })], ['E-mail', no('TEntry', { name: 'email', value: f('email') })]),
        linha(['Plano', no('TCombo', { name: 'plano', value: f('plano'), items: opcoes(NOMES_PLANOS), default_option: 'Todos' })],
          ['Status', no('TCombo', { name: 'status', value: f('status'), items: opcoes(NOMES_STATUS), default_option: 'Todos' })]),
        { kind: 'fields', slots: [[no('TLabel', { value: 'Pagamento' })], [no('TCombo', { name: 'pagamento', value: f('pagamento'), items: opcoes(PAGAMENTOS), default_option: 'Todos' })], [], []] },
      ] }],
      actions: [
        no('TButton', { name: 'btn_buscar', label: 'Buscar', icon: 'fas:magnifying-glass', class: 'btn-primary', action: acao('AssinanteList', 'on_search', { post: true }) }),
        no('TButton', { name: 'btn_novo', label: 'Novo', icon: 'fas:plus green', action: acao('AssinanteForm', 'on_clear') }),
        no('TButton', { name: 'btn_limpar', label: 'Limpar', icon: 'fas:eraser red', action: acao('AssinanteList', 'on_clear') }),
      ],
    });
    const grade = no('BootstrapDatagridWrapper', {
      columns: [coluna('id', 'Id', 'center', 820), coluna('nome', 'Nome', 'left'), coluna('plano', 'Plano', 'left', 820), coluna('pagamento', 'Pagamento', 'left', 820),
        coluna('proxima', 'Próxima cobrança', 'center', 820), coluna('valor', 'Valor', 'right', 820), coluna('status', 'Status', 'center')],
      actions: [{ label: 'Editar', icon: 'fas:pen-to-square blue' }, { label: 'Excluir', icon: 'fas:trash-can red' }],
      rows: achados.slice((pagina - 1) * limite, pagina * limite).map((a) => ({
        id: a.id,
        cells: { id: a.id, nome: a.nome, plano: `${PLANOS[a.plano]!.nome} ${a.ciclo}`, pagamento: PAGAMENTOS[a.pagamento] ?? '', proxima: dataBr(a.proxima), valor: reais(a.valor),
          status: no('TElement', { tag: 'span', attributes: { class: `label label-${STATUS[a.status]![1]}` } }, [STATUS[a.status]![0]]) },
        actions: [acao('AssinanteForm', 'on_edit', { params: { id: a.id } }), acao('AssinanteList', 'on_delete', { params: { id: a.id }, static: true })],
      })),
    });
    const paginacao = no('TPageNavigation', { count: achados.length, limit: limite, page: pagina, order: ordem, direction: direcao, limits: [10, 20, 50], action: acao('AssinanteList', 'on_reload') });
    return resposta({ commands: avisos, page: {
      class: 'AssinanteList', title: 'Assinantes', tree: no('TPage', {}, [busca, no('TPanelGroup', { footer: [paginacao] }, [grade])]),
    } });
  }

  function formulario(a: Partial<Assinante>): Resposta {
    const campo = (tipo: string, name: string, extra: Param = {}) => no(tipo, { name, value: a[name as keyof Assinante] ?? '', ...extra });
    const page: Pagina = {
      class: 'AssinanteForm', title: a.id ? 'Editar' : 'Novo',
      tree: no('TPage', {}, [no('BootstrapFormBuilder', {
        name: 'form_assinante', title: a.id ? 'Editar assinante' : 'Novo assinante',
        pages: [
          { title: 'Dados', rows: [
            linha(['Id', campo('TEntry', 'id', { editable: false, size: 110 })]),
            linha(['Nome', campo('TEntry', 'nome', { required: true, size: 576, max_length: 120 })]),
            linha(['E-mail', campo('TEntry', 'email', { required: true, size: 576, input_type: 'email' })]),
            linha(['Telefone', campo('TEntry', 'fone', { mask: '(99) 99999-9999', size: 230 })]),
            linha(['Cadastro', campo('TDate', 'cadastro', { editable: false, size: 170 })]),
          ] },
          { title: 'Assinatura', rows: [
            linha(['Plano', campo('TCombo', 'plano', { required: true, items: opcoes(NOMES_PLANOS), size: 230 })]),
            linha(['Pagamento', campo('TCombo', 'pagamento', { required: true, items: opcoes(PAGAMENTOS), size: 230 })]),
            linha(['Próxima cobrança', campo('TDate', 'proxima', { size: 170 })]),
          ] },
          { title: 'Observações', rows: [linha(['Observação', campo('TEntry', 'obs')])] },
        ],
        actions: [
          no('TButton', { name: 'btn_salvar', label: 'Salvar', icon: 'fas:floppy-disk', class: 'btn-primary', action: acao('AssinanteForm', 'on_save', { post: true }) }),
          no('TButton', { name: 'btn_limpar', label: 'Limpar', icon: 'fas:eraser red', action: acao('AssinanteForm', 'on_clear') }),
          no('TButton', { name: 'btn_voltar', label: 'Voltar', icon: 'fas:arrow-left blue', action: acao('AssinanteList', 'on_reload') }),
        ],
      })]),
    };
    return resposta({ page });
  }

  function salvar(p: Param): Resposta {
    const e: Erros['fields'] = {};
    for (const [campo, rotulo] of [['nome', 'Nome'], ['email', 'E-mail'], ['plano', 'Plano'], ['pagamento', 'Pagamento']] as const) {
      if (!txt(p[campo])) e[campo] = [`O campo ${rotulo} é obrigatório`];
    }
    if (!e.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(txt(p.email))) e.email = ['Informe um e-mail válido.'];
    if (Object.keys(e).length) return erros('form_assinante', e);
    const plano = PLANOS[txt(p.plano)];
    if (!plano || !PAGAMENTOS[txt(p.pagamento)]) return comandos({ command: 'message', kind: 'error', text: 'Plano ou forma de pagamento inválidos.' });

    const antigo = assinantes.find((a) => String(a.id) === txt(p.id));
    const ciclo = antigo?.ciclo ?? 'mensal';
    const data = /^(\d\d)\/(\d\d)\/(\d{4})$/.exec(txt(p.proxima));
    const novo: Assinante = {
      cadastro: '2026-12-22', status: 'ativa', ...antigo, ciclo,
      id: antigo?.id ?? Math.max(0, ...assinantes.map((a) => a.id)) + 1,
      nome: txt(p.nome), email: txt(p.email), fone: txt(p.fone), obs: txt(p.obs), plano: txt(p.plano), pagamento: txt(p.pagamento),
      proxima: data ? `${data[3]}-${data[2]}-${data[1]}` : null, valor: plano.valor * (ciclo === 'anual' ? 10 : 1),
    };
    assinantes = antigo ? assinantes.map((a) => (a === antigo ? novo : a)) : [...assinantes, novo];
    return comandos({ command: 'toast', kind: 'success', text: 'Registro salvo' }, { command: 'load_page', action: acao('AssinanteList', 'on_reload') });
  }

  const PAGINAS: Record<string, Record<string, (p: Param) => Resposta>> = {
    AssinanteList: {
      '': lista, on_reload: lista,
      on_search: (p) => { filtro = p; return lista({}); },
      on_clear: () => { filtro = {}; return lista({}); },
      on_delete: (p) => {
        const a = assinantes.find((x) => String(x.id) === txt(p.id));
        return a
          ? comandos({ command: 'question', title: 'Excluir registro?', text: `${a.nome} vai sair da lista.`, label_yes: 'Excluir', action_yes: acao('AssinanteList', 'delete', { params: { id: a.id }, static: true }) })
          : comandos({ command: 'message', kind: 'error', text: 'Registro não encontrado.' });
      },
      delete: (p) => {
        assinantes = assinantes.filter((x) => String(x.id) !== txt(p.id));
        return comandos({ command: 'toast', kind: 'success', text: 'Registro excluído' }, { command: 'reload' });
      },
    },
    AssinanteForm: {
      '': () => formulario({}), on_clear: () => formulario({}), on_save: salvar,
      on_edit: (p) => {
        const a = assinantes.find((x) => String(x.id) === txt(p.id));
        return a ? formulario(a) : comandos({ command: 'message', kind: 'error', text: 'Registro não encontrado.', action: acao('AssinanteList', 'on_reload') });
      },
    },
    ...criarExemplos({ resposta, comandos, erros, linha }),
    ...criarExemplosDaF4({ resposta, comandos }),
    ExemploComponentes: { '': exemplo, on_comando: (p) => comandos(...(EXEMPLOS[txt(p.qual)] ?? [])) },
  };

  function exemplo(): Resposta {
    const botao = (label: string, qual: string, icon: string) => no('TButton', { label, icon, action: acao('ExemploComponentes', 'on_comando', { static: true, params: { qual } }) });
    return resposta({ page: { class: 'ExemploComponentes', title: 'Componentes', tree: no('TPage', {}, [
      no('TPanelGroup', { title: 'Mensagens', collapsible: true }, [no('THBox', {}, [
        botao('Informação', 'info', 'fas:circle-info blue'), botao('Aviso', 'warning', 'fas:triangle-exclamation orange'), botao('Erro', 'error', 'fas:circle-xmark red'),
        botao('Pergunta', 'question', 'fas:circle-question blue'), botao('Toasts', 'toast', 'fas:bell gray'), botao('Depuração', 'dump', 'fas:bug gray'),
      ])]),
      no('BootstrapFormBuilder', { name: 'form_campos', title: 'Campos', pages: [{ title: null, rows: [
        linha(['CPF', no('TEntry', { name: 'cpf', mask: '999.999.999-99' })], ['Valor', no('TEntry', { name: 'valor', numeric_mask: { decimals: 2, decimal_separator: ',', thousand_separator: '.' }, value: '1.234,56' })]),
        linha(['Senha', no('TPassword', { name: 'senha', value: '' })], ['Nascimento', no('TDate', { name: 'nascimento', value: '1990-03-14' })]),
        { kind: 'fields', slots: [[no('TLabel', { value: 'Período' })], [no('TDate', { name: 'de', size: 170 }), no('TLabel', { value: 'até' }), no('TDate', { name: 'ate', size: 170, label: 'Período, fim' })]] },
        { kind: 'fields', layout: ['col-sm-4', 'col-sm-8'], slots: [[no('TEntry', { name: 'cep', label: 'CEP', placeholder: 'CEP', mask: '99999-999' })], [no('TEntry', { name: 'rua', label: 'Rua', placeholder: 'Rua', inner_icon: { icon: 'fas:location-dot' } })]] },
      ] }] }),
      no('TNotebook', { pages: [
        { title: 'Primeira aba', children: [no('TLabel', { value: 'Texto em negrito e azul', decoration: 'b', color: '#2b6cd0' })] }, { title: 'Segunda aba', children: ['Conteúdo da segunda aba.'] },
      ] }),
    ]) } });
  }
  const EXEMPLOS: Record<string, Comando[]> = {
    info: [{ command: 'message', kind: 'info', text: 'Tudo certo.\nO texto aceita quebra de linha.' }],
    warning: [{ command: 'message', kind: 'warning', text: 'Confira os dados antes de seguir.' }],
    error: [{ command: 'message', kind: 'error', text: 'Não deu para concluir.' }],
    question: [{ command: 'question', text: 'Quer continuar?' }],
    toast: (['success', 'info', 'warning', 'error'] as const).map((kind) => ({ command: 'toast', kind, text: `Exemplo de ${kind}`, place: 'top right' })),
    dump: [{ command: 'dump', title: 'param', text: '{"id": 603}', time: '14:30:00' }],
  };

  function atender(metodo: string, url: URL, cabecalhos: Record<string, unknown>, corpo: string): { status: number; corpo: unknown } {
    const falha = (status: number, text: string) => ({ status, corpo: comandos({ command: 'message', kind: 'error', text }) });
    if (url.pathname === '/engine/shell') return { status: 200, corpo: casca };
    if (metodo !== 'POST') return falha(405, 'Método não aceito.');
    if (cabecalhos['x-requested-with'] !== 'nucleo') return falha(403, 'Pedido recusado.');
    const classe = PAGINAS[url.searchParams.get('class') ?? ''];
    const nome = url.searchParams.get('method') ?? '';
    const tratar = classe && Object.hasOwn(classe, nome) ? classe[nome] : undefined;
    if (!tratar) return falha(404, 'Página não encontrada.');
    let pedido: { params?: Param; form?: { data?: Param } | null; from_url?: boolean };
    try { pedido = JSON.parse(corpo || '{}'); } catch { return falha(400, 'Pedido inválido.'); }
    if (pedido.from_url && !LEITURA.has(nome)) return falha(403, 'Esta ação não pode ser aberta por link.');
    return { status: 200, corpo: tratar({ ...pedido.params, ...pedido.form?.data }) };
  }
  /** POST /engine/upload. Aqui o arquivo é descartado; o Python guarda e confere extensão e tamanho de novo. */
  function receberArquivo(cabecalhos: Record<string, unknown>, dados: FormData): { status: number; corpo: unknown } {
    const arquivo = dados.get('file');
    if (cabecalhos['x-requested-with'] !== 'nucleo' || !(arquivo instanceof File)) return { status: 400, corpo: comandos({ command: 'message', kind: 'error', text: 'Envio inválido.' }) };
    if (/\.(php\d?|phtml|py|exe|sh|cgi|html?)$/i.test(arquivo.name)) return { status: 200, corpo: comandos({ command: 'message', kind: 'error', text: 'Tipo de arquivo não aceito.' }) };
    return { status: 200, corpo: resposta({ data: { file_name: arquivo.name, upload_id: `u${++pedidos}` } }) };
  }
  return { atender, receberArquivo };
}
