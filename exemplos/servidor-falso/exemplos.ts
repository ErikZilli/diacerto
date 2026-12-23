// Telas de exemplo dos componentes da F3, no formato que o Python vai mandar. Dados fictícios.
import type { Comando, Erros, Filho, No, Resposta } from '../../lib/nucleo-react/engine/contrato.ts';
import { acao, no, semAcento, txt, type Param } from './servidor.ts';

interface Ajuda {
  resposta: (r: Partial<Resposta>) => Resposta;
  comandos: (...c: Comando[]) => Resposta;
  erros: (form: string, fields: Erros['fields']) => Resposta;
  linha: (...pares: [string, No][]) => unknown;
}
const NUMERO = { decimals: 2, decimal_separator: ',', thousand_separator: '.' };
const DIAS: [string, string][] = [['seg', 'Segunda'], ['ter', 'Terça'], ['qua', 'Quarta'], ['qui', 'Quinta'], ['sex', 'Sexta']];
const CIDADES = 'Araranguá Balneário Camboriú Blumenau Chapecó Criciúma Florianópolis Içara Itajaí Jaraguá do Sul Joinville Lages Palhoça São José Tubarão'
  .match(/(Balneário Camboriú|Jaraguá do Sul|São José|\S+)/g)!.map((c, i): [string, string] => [String(i + 1), c]);
const PACOTES: [string, string, string][] = [['1', 'Essencial', 'R$ 59,90'], ['2', 'Completo', 'R$ 99,90'], ['3', 'Exclusivo', 'R$ 179,90']];

export function criarExemplos({ resposta, comandos, erros, linha }: Ajuda): Record<string, Record<string, (p: Param) => Resposta>> {
  const tela = (classe: string, title: string, children: Filho[]) => resposta({ page: { class: classe, title, tree: no('TPage', {}, children) } });
  const larga = (rotulo: string, campo: No) => ({ kind: 'fields', layout: ['col-sm-2', 'col-sm-10'], slots: [[no('TLabel', { value: rotulo })], [campo]] });
  const salvar = (classe: string) => no('TButton', { name: 'btn_salvar', label: 'Salvar', icon: 'fas:floppy-disk', class: 'btn-primary', action: acao(classe, 'on_save', { post: true, static: true }) });
  const recebido = (p: Param) => comandos({ command: 'dump', title: 'Recebido', text: JSON.stringify(p, null, 2), time: '14:30:00' }, { command: 'toast', kind: 'success', text: 'Registro salvo' });

  const campos = () => tela('ExemploCampos', 'Campos', [no('BootstrapFormBuilder', {
    name: 'form_campos', title: 'Todos os campos',
    pages: [
      { title: 'Escolha', rows: [
        linha(['Cidade', no('TCombo', { name: 'cidade', items: CIDADES, search: true, value: '7' })], ['Cliente', no('TUniqueSearch', { name: 'cliente', service: acao('ExemploBusca', 'on_search', { params: { signed: 'demo' } }), min_length: 2, placeholder: 'Digite o nome' })]),
        linha(['Dias', no('TMultiCombo', { name: 'dias', items: DIAS, value: ['seg', 'qua'] })], ['Etiquetas', no('TMultiEntry', { name: 'etiquetas', value: ['vip', 'atacado'], max_size: 5 })]),
        linha(['Atende', no('TCheckGroup', { name: 'atende', items: DIAS, layout: 'horizontal', check_all: true, value: ['ter'] })], ['Turno', no('TRadioGroup', { name: 'turno', items: [['m', 'Manhã'], ['t', 'Tarde'], ['n', 'Noite']], use_button: true, value: 'm' })]),
        linha(['Ativo', no('TCheckButton', { name: 'ativo', index_value: '1', value: '1', use_switch: true, caption: 'Pode receber cobrança' })], ['Aceite', no('TCheckButton', { name: 'aceite', index_value: 'S', caption: 'Li e aceito os termos' })]),
        linha(['Vendedores', no('TSelect', { name: 'vendedores', items: [['1', 'Ana'], ['2', 'Bruno'], ['3', 'Carla'], ['4', 'Daniel']], value: ['2'], height: 112 })], ['Ícone', no('TIcon', { name: 'icone', value: 'fas:dumbbell' })]),
        linha(['Pacote', no('TSeekButton', { name: 'pacote', size: 130, action: acao('PacoteSeek', ''), exit_action: acao('PacoteSeek', 'on_exit', { static: true, post: true }), auxiliar: no('TEntry', { name: 'pacote_nome', label: 'Nome do pacote', editable: false }) })]),
      ] },
      { title: 'Texto e número', rows: [
        linha(['Valor', no('TNumeric', { name: 'valor', value: '1234.5', numeric_mask: NUMERO })], ['Vagas', no('TSpinner', { name: 'vagas', min: 0, max: 20, value: 8 })]),
        linha(['Desconto', no('TSlider', { name: 'desconto', min: 0, max: 50, step: 5, value: 15 })], ['Cor', no('TColor', { name: 'cor', value: '#2b6cd0' })]),
        linha(['Início', no('TDateTime', { name: 'inicio', value: '2026-12-22T14:30:00' })], ['Horário', no('TTime', { name: 'horario', value: '08:00' })]),
        { kind: 'content', slots: [[no('TFormSeparator', { text: 'Descrição' })]] },
        larga('Resumo', no('TText', { name: 'resumo', height: 76, max_length: 200, value: 'Visita em grupo, com até oito pessoas.' })),
        larga('Página', no('THtmlEditor', { name: 'pagina', height: 150, max_length: 2000, value: '<h3>Visita à loja</h3><p>Traga <b>documento</b> e <i>caneta</i>.</p><ul><li>Grupo da manhã</li><li>Grupo da noite</li></ul>' })),
      ] },
    ],
    actions: [salvar('ExemploCampos'), no('TButton', { name: 'btn_inserir', label: 'Inserir texto', icon: 'fas:i-cursor', action: acao('ExemploCampos', 'on_inserir', { static: true }) })],
  })]);

  const listas = () => tela('ExemploListas', 'Listas e arquivos', [no('BootstrapFormBuilder', {
    name: 'form_listas', title: 'Venda',
    pages: [{ title: null, rows: [
      { kind: 'content', slots: [[no('TArrowStep', { name: 'etapa', label: 'Etapa', value: 'pagamento', items: [['pedido', 'Pedido'], ['pagamento', 'Pagamento'], ['envio', 'Envio'], ['entregue', 'Entregue']], action: acao('ExemploListas', 'on_etapa', { static: true, post: true }) })]] },
      { kind: 'content', slots: [[no('TFieldList', {
        name: 'itens', label: 'Itens', sortable: true, removable: true, clonable: true,
        fields: [
          { label: 'Produto', width: '46%', field: no('TEntry', { name: 'produto' }) },
          { label: 'Qtd', width: 150, field: no('TSpinner', { name: 'qtd', min: 1, stepper: false }) },
          { label: 'Valor', sum: true, field: no('TNumeric', { name: 'valor', numeric_mask: NUMERO }) },
          { uniqid: true, field: no('THidden', { name: 'codigo' }) },
        ],
        rows: [{ produto: 'Caderno grande', qtd: 1, valor: '99.90', codigo: 'a1' }, { produto: 'Caneta azul', qtd: 2, valor: '35.00', codigo: 'a2' }],
      })]] },
      linha(['Contrato', no('TFile', { name: 'contrato', extensions: ['pdf', 'docx'], limit_size: 5, service: acao('ExemploListas', ''), value: { file_id: 'f1', file_name: 'contrato-assinado.pdf', url: '/engine/shell' } })], ['Fotos', no('TMultiFile', { name: 'fotos', extensions: ['png', 'jpg'], gallery: { width: 96, height: 72 }, service: acao('ExemploListas', '') })]),
      linha(['Disponíveis', no('TSortList', { name: 'livres', items: DIAS.slice(0, 3), connected_to: ['escolhidos'] })], ['Escolhidos', no('TSortList', { name: 'escolhidos', items: DIAS.slice(3), connected_to: ['livres'], limit: 4 })]),
      larga('Permissões', no('TCheckList', { name: 'permissoes', height: 210, value: ['1'], columns: [{ name: 'nome', label: 'Programa' }, { name: 'modulo', label: 'Módulo' }],
        rows: [['1', 'Clientes', 'Cadastros'], ['2', 'Pacotes', 'Cadastros'], ['3', 'Faturas', 'Financeiro']].map(([id, nome, modulo]) => ({ id, cells: { nome, modulo } })) })),
    ] }],
    actions: [salvar('ExemploListas')],
  })]);

  const vendas = [
    { id: 1, cliente: 'Ana Bruno', pacote: 'Completo', valor: 9990, desde: '2024' }, { id: 2, cliente: 'Carla Dias', pacote: 'Completo', valor: 9990, desde: '2025' },
    { id: 3, cliente: 'Elisa Farias', pacote: 'Essencial', valor: 5990, desde: '2026' }, { id: 4, cliente: 'Hugo Klein', pacote: 'Essencial', valor: 5490, desde: '2023' },
  ];
  const reais = (c: number) => (c / 100).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
  const grade = () => {
    const rows = ['Completo', 'Essencial'].flatMap((pacote) => {
      const doPacote = vendas.filter((v) => v.pacote === pacote);
      return [
        { kind: 'group', level: 0, label: `Pacote: ${pacote}` },
        ...doPacote.map((v) => ({
          id: v.id, search_text: `${v.cliente} ${v.pacote}`, cells: { cliente: v.cliente, desde: v.desde, valor: reais(v.valor) },
          edits: { valor: { value: (v.valor / 100).toFixed(2).replace('.', ','), action: acao('ExemploGrade', 'on_inline_edit', { params: { key: v.id }, static: true }) } },
          popover: { title: v.cliente, content: [`Cliente desde ${v.desde}, pacote ${v.pacote}.`], side: 'top' },
          actions: [[null, acao('ExemploGrade', 'on_ver', { params: { id: v.id }, static: true }), null, acao('ExemploGrade', 'on_ver', { params: { id: v.id }, static: true })]],
        })),
        { kind: 'subtotal', level: 0, cells: { cliente: 'Subtotal', valor: reais(doPacote.reduce((t, v) => t + v.valor, 0)) } },
      ];
    });
    return tela('ExemploGrade', 'Datagrid', [no('TPanelGroup', { title: 'Vendas por pacote', header_actions: [no('TEntry', { name: 'busca_rapida', label: 'Busca rápida', placeholder: 'Busca rápida', size: 220, inner_icon: { icon: 'fas:magnifying-glass' } })] }, [
      no('BootstrapDatagridWrapper', {
        search_input: 'busca_rapida', rows, footer: { cliente: 'Total', valor: reais(vendas.reduce((t, v) => t + v.valor, 0)) },
        columns: [{ name: 'cliente', label: 'Cliente', searchable: true }, { name: 'desde', label: 'Desde', align: 'center', auto_hide: 820 }, { name: 'valor', label: 'Valor', align: 'right' }],
        actions: [{ kind: 'group', label: 'Ações', icon: 'fas:bars', items: [{ header: 'Registro' }, { label: 'Ver', icon: 'fas:eye blue' }, { separator: true }, { label: 'Imprimir', icon: 'fas:print' }] }],
      }),
    ])]);
  };

  const recipientes = () => {
    const item = (label: string, icon: string, extra: Param = {}) => no('TMenuItem', { label, icon, ...extra });
    const ir = { action: acao('ExemploGrade', '') };
    return tela('ExemploRecipientes', 'Recipientes', [
      no('TMenuBar', { items: [item('Cadastros', 'fas:folder', { items: [item('Clientes', 'fas:users', { action: acao('ClienteList', '') }), item('Datagrid', 'fas:table', ir)] }), item('Relatórios', 'fas:chart-bar', ir), item('Site', 'fas:globe', { url: 'https://example.com' })] }),
      no('TPanelGroup', { title: 'Recipientes' }, [no('TVBox', {}, [
        no('THBox', {}, [no('TExpander', { label: 'Filtros', icon: 'fas:filter' }, [no('TEntry', { name: 'filtro', label: 'Nome', placeholder: 'Nome' })]), no('TExpander', { label: 'Mais opções', class: 'btn-primary' }, ['Conteúdo livre.'])]),
        no('TFrame', { legend: 'Endereço' }, [no('TElement', { tag: 'p' }, ['Rua das Palmeiras, 100']), no('TElement', { tag: 'p' }, ['Içara, SC'])]),
        no('TTable', { border: 1, width: '100%' }, [
          no('TTableRow', { section: 'thead' }, [no('TTableCell', { tag: 'th' }, ['Turma']), no('TTableCell', { tag: 'th', align: 'right' }, ['Vagas'])]),
          no('TTableRow', {}, [no('TTableCell', {}, ['Manhã']), no('TTableCell', { align: 'right' }, ['8'])]), no('TTableRow', {}, [no('TTableCell', {}, ['Noite']), no('TTableCell', { align: 'right' }, ['3'])]),
        ]),
        no('TScroll', { height: 90, margin: 12 }, Array.from({ length: 8 }, (_, i) => no('TElement', { tag: 'p' }, [`Linha ${i + 1} da área com rolagem.`]))),
        no('TPanel', { width: '100%', height: 80, items: [{ col: 10, row: 10, children: [no('TLabel', { value: 'Posição 10, 10', decoration: 'b' })] }, { col: 170, row: 40, children: [no('TLabel', { value: 'Posição 170, 40' })] }] }),
      ])]),
      no('TPanelGroup', { title: 'Menu e página em quadro' }, [no('TVBox', {}, [
        no('TMenu', { items: [item('Cadastros', 'fas:folder', { items: [item('Datagrid', 'fas:table', ir)] }), item('Avisos', 'fas:bell', { ...ir, right: no('TElement', { tag: 'span', attributes: { class: 'label label-info' } }, ['3']) })] }),
        no('TPageFrame', { class: 'ExemploGrade', height: 320 }),
      ])]),
    ]);
  };

  const seek = () => resposta({ page: {
    class: 'PacoteSeek', title: 'Escolher pacote', target: 'window', window: { width: 560 },
    tree: no('TPage', {}, [no('TDataGrid', {
      columns: [{ name: 'id', label: 'Id', align: 'center' }, { name: 'nome', label: 'Pacote' }, { name: 'valor', label: 'Valor', align: 'right' }], actions: [{ label: 'Escolher', icon: 'fas:check green' }],
      rows: PACOTES.map(([id, nome, valor]) => ({ id, cells: { id, nome, valor }, actions: [acao('PacoteSeek', 'on_select', { params: { id }, static: true })] })),
    })]),
  } });
  const preencher = (id: string): Comando => ({ command: 'send_data', form: 'form_campos', data: { pacote: id, pacote_nome: PACOTES.find((x) => x[0] === id)?.[1] ?? '' } });

  return {
    ExemploCampos: { '': campos, on_save: recebido, on_inserir: () => comandos(...(['resumo', 'pagina'] as const).map((field): Comando => ({ command: 'insert_content', form: 'form_campos', field, content: ' Inserido.' }))) },
    ExemploListas: {
      '': listas, on_etapa: (p) => comandos({ command: 'toast', kind: 'info', text: `Etapa: ${txt(p.value)}` }),
      on_save: (p) => {
        const vazias = (p.itens as Param[]).flatMap((x, i) => (txt(x.produto) ? [] : [[`itens.${i}.produto`, ['Informe o produto.']] as const]));
        return vazias.length ? erros('form_listas', Object.fromEntries(vazias.map(([k, v]) => [k, [...v]]))) : recebido(p);
      },
    },
    ExemploGrade: {
      '': grade, on_ver: (p) => comandos({ command: 'message', kind: 'info', text: `Venda ${txt(p.id)}.` }),
      on_inline_edit: (p) => {
        const venda = vendas.find((v) => v.id === Number(p.key));
        const valor = /^\d+(,\d{1,2})?$/.test(txt(p.value)) ? Math.round(Number(txt(p.value).replace(',', '.')) * 100) : null;
        if (!venda || p.field !== 'valor' || valor === null) return comandos({ command: 'message', kind: 'error', text: 'Valor inválido.' });
        venda.valor = valor;
        return comandos({ command: 'toast', kind: 'success', text: 'Valor alterado.' }, { command: 'reload' });
      },
    },
    ExemploRecipientes: { '': recipientes },
    PacoteSeek: { '': seek, on_select: (p) => comandos(preencher(txt(p.id)), { command: 'close_window' }), on_exit: (p) => comandos(preencher(txt(p.pacote))) },
    ExemploBusca: { on_search: (p) => resposta({ data: [['1', 'Marina Couto'], ['2', 'Marcos Vieira'], ['3', 'Tatiana Esteves']].filter(([, n]) => semAcento(n!).includes(semAcento(txt(p.value)))) }) },
  };
}
