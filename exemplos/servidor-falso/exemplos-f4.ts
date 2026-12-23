// Telas de exemplo das peças da F4, no formato que o Python vai mandar. Dados fictícios.
import type { Comando, Filho, Resposta } from '../../lib/nucleo-react/engine/contrato.ts';
import { acao, no, txt, type Param } from './servidor.ts';

interface Ajuda { resposta: (r: Partial<Resposta>) => Resposta; comandos: (...c: Comando[]) => Resposta }
const REAIS = { number_prefix: 'R$', numeric_mask: { decimals: 2, decimal_separator: ',', thousand_separator: '.' } };
const el = (tag: string, children: Filho[], attributes: Record<string, unknown> = {}) => no('TElement', { tag, attributes }, children);
const painel = (title: string, ...children: Filho[]) => no('TPanelGroup', { title }, [no('TVBox', {}, children)]);

export function criarExemplosDaF4({ resposta, comandos }: Ajuda): Record<string, Record<string, (p: Param) => Resposta>> {
  const tela = (classe: string, title: string, ...children: Filho[]) => resposta({ page: { class: classe, title, tree: no('TPage', {}, children) } });
  const avisar = (texto: (p: Param) => string) => (p: Param) => comandos({ command: 'toast', kind: 'success', text: texto(p) });
  const estatica = (classe: string, metodo: string, params: Param = {}) => acao(classe, metodo, { static: true, params });
  const ver = (texto: string) => estatica('ExemploPecas', 'on_ver', { texto });
  const migalhas = (...rotulos: string[]) => rotulos.map((label) => ({ label, action: ver(label) }));

  const pecas = () => tela('ExemploPecas', 'Peças',
    painel('Peças simples',
      no('TBreadCrumb', { items: [...migalhas('Cadastros', 'Clientes'), { label: 'Joana Prates' }] }),
      no('TPageStep', { items: migalhas('Dados', 'Pacote', 'Pagamento', 'Confirmação'), selected: 'Pagamento' }),
      no('TPillBar', { items: migalhas('Todos', 'Ativos', 'Suspensos'), selected: 'Ativos' }),
      no('THBox', {}, [
        no('TTextDisplay', { value: 'R$ 1.840,00', decoration: 'b', size: 14, toggle_visibility: true }), no('TActionLink', { value: 'Ver extrato', icon: 'fas:receipt', action: ver('Extrato') }),
        no('THyperLink', { value: 'Site do estúdio', href: 'https://exemplo.com.br', icon: 'fas:arrow-up-right-from-square' }), no('TImage', { icon: 'fas:user #ffffff #2b6cd0' }), no('TMiniLoader', { size: 9 }),
        no('TDropDown', { label: 'Exportar', icon: 'fas:download', items: [{ kind: 'header', label: 'Arquivo' }, { label: 'PDF', icon: 'far:file-pdf red', action: ver('PDF') }, { label: 'Planilha', icon: 'far:file-excel green', action: ver('Planilha') }, { kind: 'separator' }, { label: 'Imprimir', icon: 'fas:print', action: ver('Imprimir') }] }),
      ]),
      no('TProgressBar', { value: 68, label: 'Meta do mês', class: 'success' }), no('TProgressBar', { value: 91, mask: '{value} de 100 clientes', label: 'Clientes', class: 'warning' }),
      no('TExceptionView', { message: 'Não deu para gravar a fatura 118.', trace: [{ file: 'app/control/fatura_form.py', line: 42, call: 'FaturaForm.on_save' }, { file: 'nucleo/database/trecord.py', line: 310, call: 'Fatura.store' }] })),
    painel('Modelo, histórico e pastas',
      no('THtmlRenderer', {
        template: [el('h3', ['Olá, {{cliente.nome}}']), el('p', ['Você tem ', el('b', ['{{total}}']), ' visitas nesta semana:']), el('ul', [no('TSection', { name: 'visitas' }, [el('li', ['{{dia}}, {{hora}}: {{nome}}'])])]), '{{botao}}'],
        data: { cliente: { nome: 'Joana <b>Prates</b>' }, total: 2, visitas: [{ dia: 'Terça', hora: '08:00', nome: 'Visita ao depósito' }, { dia: 'Quinta', hora: '18:30', nome: 'Entrevista' }] },
        components: { botao: no('TButton', { label: 'Remarcar', icon: 'fas:calendar', action: ver('Remarcar') }) },
      }),
      no('TTimeline', { final_icon: 'fas:flag-checkered', items: [
        { id: 1, label: '22/12/2026', time: '14:20', title: 'Pagamento recebido', children: ['Fatura 118, R$ 179,90 no Pix.'], icon: 'fas:check #ffffff #1d7f50', actions: [{ label: 'Ver fatura', icon: 'fas:receipt', action: ver('Fatura 118') }] },
        { id: 2, label: '22/12/2026', time: '09:05', title: 'Lembrete enviado', children: ['Aviso de vencimento por e-mail.'], icon: 'fas:envelope #ffffff #2b6cd0' },
        { id: 3, label: '01/12/2026', title: 'Pacote trocado', children: ['De Essencial para Exclusivo.'], icon: 'fas:arrows-rotate #ffffff #6b737c' },
      ] }),
      no('TTreeView', { item_icon: 'far:file-lines gray', item_action: estatica('ExemploPecas', 'on_item'), items: [
        { key: 'c', label: 'Contratos', items: [{ key: 'c1', label: 'Joana Prates.pdf' }, { key: 'c2', label: 'Marcos Vieira.pdf' }] }, { key: 'n', label: 'Notas fiscais', items: [{ key: 'd', label: 'Dezembro', items: [{ key: 'n1', label: 'NF 1042.xml' }] }] },
      ] })),
    painel('Códigos e calendário',
      no('THBox', {}, [
        no('TQRCodeDisplay', { value: 'https://exemplo.com.br/pagar/118', height: 170 }), no('TBarcodeDisplay', { value: '7891234567895', barcode_type: 'ean13', height: 90 }),
        no('TCalendar', { year: 2026, month: 12, selected_days: [22, 24], highlight_weekend: true, width: 330, height: 270, action: estatica('ExemploPecas', 'on_dia') }),
      ]),
      no('TSourceCode', { row_numbers: true, content: 'from nucleo.control import TPage\n\n\nclass Inicio(TPage):\n    # Abre a lista de clientes\n    def on_reload(self, param):\n        limite = param.get("limit", 10)\n        return self.carregar(limite)\n' })),
    painel('Formulário',
      no('TForm', { name: 'form_pecas' }, [no('TVBox', {}, [
        no('TLikertScale', { name: 'nota', label: 'Como foi a visita?', full_width: true, value: 4, items: [['1', 'Péssima'], ['2', 'Ruim'], ['3', 'Regular'], ['4', 'Boa'], ['5', 'Ótima']], change_action: acao('ExemploPecas', 'on_nota', { static: true, post: true }) }),
        no('TFile', { name: 'foto', service: acao('ExemploListas', ''), popover: { title: 'Foto do cliente' }, value: { file_id: 'f9', file_name: 'joana.png', url: '/favicon.svg' } }),
      ])]),
      no('TModalForm', {
        name: 'form_entrar', title: 'Entrar',
        rows: [{ kind: 'content', children: ['Use o e-mail cadastrado no estúdio.'] }, { kind: 'field', label: 'E-mail', field: no('TEntry', { name: 'login' }), floating: true }, { kind: 'field', label: 'Senha', field: no('TPassword', { name: 'senha' }), floating: true }],
        actions: [no('TButton', { label: 'Continuar', icon: 'fas:arrow-right-to-bracket', action: acao('ExemploPecas', 'on_entrar', { static: true, post: true }) })],
        footer_actions: [no('TActionLink', { value: 'Esqueci a senha', class: 'btn', action: ver('Esqueci a senha') })],
      })));

  const editar = (id: number) => estatica('ExemploQuadro', 'on_ver', { id });
  const cartao = (id: number, title: string, texto: string, color?: string) => ({ id, title, color, children: [el('p', [texto])], actions: [editar(id), id === 3 ? null : estatica('ExemploQuadro', 'on_excluir', { id })] });
  const quadro = () => tela('ExemploQuadro', 'Quadro e cartões',
    no('TKanban', {
      item_drop_action: estatica('ExemploQuadro', 'on_item'), stage_drop_action: estatica('ExemploQuadro', 'on_etapa'),
      item_actions: [{ label: 'Editar', icon: 'far:edit blue' }, { label: 'Excluir', icon: 'far:trash-can red' }],
      stages: [
        { id: 'novo', title: 'Contato', items: [cartao(1, 'Joana Prates', 'Quer visita à noite.', '#2b6cd0'), cartao(2, 'Pedro Sá', 'Veio pelo Instagram.')], actions: [{ label: 'Renomear', icon: 'fas:pen', action: editar(0) }], shortcuts: [{ label: 'Novo contato', icon: 'fas:plus', action: editar(0) }] },
        { id: 'visita', title: 'Visita técnica', items: [cartao(3, 'Lia Campos', 'Terça às 8h, com a Ana.', '#ffb224')], shortcuts: [{ label: 'Marcar visita', icon: 'fas:plus', action: editar(0) }] },
        { id: 'proposta', title: 'Proposta', items: [cartao(4, 'Bruno Dias', 'Pacote Exclusivo, R$ 179,90.', '#2b6cd0'), cartao(5, 'Carla Nunes', 'Pediu desconto.')] },
        { id: 'fechado', title: 'Fechado', items: [cartao(6, 'Rita Moura', 'Começa dia 5 de janeiro.', '#1d7f50')] },
      ],
    }),
    no('TForm', { name: 'form_busca_cartoes' }, [no('TEntry', { name: 'busca_cartao', label: 'Buscar pacote', placeholder: 'Buscar pacote', size: 280 })]),
    no('TCardView', {
      search: 'busca_cartao', item_width: 270, actions: [{ label: 'Editar', icon: 'far:edit blue' }, { label: 'Copiar', icon: 'far:copy' }, { label: 'Excluir', icon: 'far:trash-can red' }], action_groups: [{ title: 'Mais', actions: [1, 2] }],
      default_click: { head: true, body: false },
      items: [['Essencial', 'R$ 59,90', '2 visitas por semana', '#6b737c'], ['Completo', 'R$ 99,90', '4 visitas por semana', '#2b6cd0'], ['Exclusivo', 'R$ 179,90', 'Visitas livres e avaliação', '#1d7f50']].map(([nome, valor, texto, color], i) => ({
        id: i + 1, color, title: [nome!], search_text: `${nome} ${texto}`, children: [el('p', [el('b', [valor!]), ' por mês']), el('p', [texto!])], actions: [editar(i + 1), editar(i + 1), estatica('ExemploQuadro', 'on_excluir', { id: i + 1 })],
      })),
    }),
    painel('Arquivos', no('TIconView', {
      double_click: true, move_action: estatica('ExemploQuadro', 'on_mover'),
      items: [
        { id: 'p1', icon: 'fas:folder #ffb224', label: 'Contratos', info: { id: 'p1' }, drop: true, menu: [{ label: 'Abrir', icon: 'far:folder-open', action: editar(1) }] }, { id: 'p2', icon: 'fas:folder #ffb224', label: 'Notas', info: { id: 'p2' }, drop: true },
        ...([['a1', 'far:file-pdf red', 'Joana Prates.pdf'], ['a2', 'far:file-excel green', 'Vendas.xlsx'], ['a3', 'far:file-image blue', 'Fachada.png']] as const).map(([id, icon, label]) => ({
          id, icon, label, info: { id }, drag: true, popover: { title: label, content: ['Enviado em 22/12/2026'] }, menu: [{ label: 'Abrir', icon: 'fas:eye', action: editar(2) }, { kind: 'separator' }, { label: 'Excluir', icon: 'far:trash-can red', action: editar(3) }],
        })),
      ],
    })));

  const evento = (id: number, title: string, start: string, end: string, color?: string) => ({ id, title, start, end, color, popover: { title, content: [`Início: ${start.slice(11, 16) || 'dia inteiro'}`] } });
  const EVENTOS = [
    evento(1, 'Visita ao depósito', '2026-12-21T08:00:00', '2026-12-21T09:00:00'), evento(2, 'Avaliação da Joana', '2026-12-22T14:00:00', '2026-12-22T15:30:00', '#1d7f50'), evento(3, 'Entrevista', '2026-12-22T14:30:00', '2026-12-22T15:30:00', '#ffc63d'),
    evento(4, 'Reunião dos vendedores', '2026-12-23T10:00:00', '2026-12-23T11:30:00', '#6a4ce2'), evento(5, 'Recesso', '2026-12-24', '2026-12-27', '#bb303b'), evento(6, 'Visita à fábrica', '2026-12-22T08:00:00', '2026-12-22T09:00:00'), evento(7, 'Visita técnica', '2026-12-22T17:00:00', '2026-12-22T18:00:00', '#1d7f50'),
  ];
  const agenda = () => tela('ExemploAgenda', 'Agenda e Gantt',
    no('TFullCalendar', {
      current_date: '2026-12-22', min_time: '07:00:00', max_time: '20:00:00', business_days: [1, 2, 3, 4, 5], reload_action: acao('ExemploAgenda', 'on_eventos'),
      event_click_action: estatica('ExemploAgenda', 'on_evento'), day_click_action: estatica('ExemploAgenda', 'on_dia'), event_update_action: estatica('ExemploAgenda', 'on_mudar'),
    }),
    no('TGantt', {
      title: 'Salas do estúdio', view_mode: 'MODE_DAYS', size: 'sm', start_date: '2026-12-21', end_date: '2027-01-10', striped_rows: true, minutes_step: 1440, drag_scroll: true,
      rows: [{ id: 1, title: 'Sala 1' }, { id: 2, title: 'Sala 2' }, { id: 3, title: 'Sala de reunião' }],
      events: [
        { id: 1, row_id: 1, title: 'Pintura', start_time: '2026-12-22T00:00:00', end_time: '2026-12-27T00:00:00', percent: 60 }, { id: 2, row_id: 1, title: 'Piso', start_time: '2026-12-25T00:00:00', end_time: '2026-12-31T00:00:00', color: '#b86e00', percent: 10 },
        { id: 3, row_id: 2, title: 'Curso de férias', start_time: '2027-01-02T00:00:00', end_time: '2027-01-09T00:00:00', color: '#1d7f50' }, { id: 4, row_id: 3, title: 'Manutenção', start_time: '2026-12-28T00:00:00', end_time: '2026-12-30T00:00:00', color: '#bb303b', percent: 100 },
      ],
      navigation: { previous: ir('Período anterior'), today: ir('Hoje'), next: ir('Próximo período') },
      day_click_action: estatica('ExemploAgenda', 'on_vazio'), event_click_action: estatica('ExemploAgenda', 'on_evento'), event_update_action: estatica('ExemploAgenda', 'on_mudar'),
    }));
  const ir = (texto: string) => estatica('ExemploPecas', 'on_ver', { texto });

  const MESES = ['Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez'];
  const graficos = () => tela('ExemploGraficos', 'Gráficos',
    el('div', [
      no('TNumericIndicator', { ...REAIS, title: 'Receita do mês', value: '48230.5', icon: 'fas:coins', color: '#1d7f50' }), no('TNumericIndicator', { title: 'Clientes ativos', value: 603, icon: 'fas:users', color: '#2b6cd0' }),
      no('TNumericIndicator', { title: 'Faturas vencidas', value: 20, icon: 'fas:triangle-exclamation', color: '#ffc63d' }),
    ], { class: 'grade-de-paineis' }),
    el('div', [
      no('TLineChart', { ...REAIS, title: 'Receita por pacote', x_labels: MESES, datasets: [{ name: 'Exclusivo', data: [15200, 16100, 17900, 19400, 21000, 23800] }, { name: 'Completo', data: [12100, 12400, 11800, 13200, 14100, 14900] }, { name: 'Essencial', data: [8100, 7900, null, 8800, 9000, 9500] }] }),
      no('TBarChart', { title: 'Clientes novos', y_label: 'Clientes por mês', x_labels: MESES, datasets: [{ name: 'Novos', data: [31, 28, 42, 37, 51, 24] }] }),
      no('TBarChart', { title: 'Visitas por turno', stack: true, x_labels: MESES, datasets: [{ name: 'Manhã', data: [82, 90, 95, 88, 97, 60] }, { name: 'Tarde', data: [40, 44, 39, 52, 58, 31] }, { name: 'Noite', data: [71, 75, 80, 84, 90, 47] }] }),
      no('TBarChart', { ...REAIS, title: 'Receita por cidade', horizontal: true, x_labels: ['Içara', 'Criciúma', 'Florianópolis', 'Balneário Rincão'], datasets: [{ name: 'Receita', data: ['18200.00', '14950.50', '9120.00', '5960.00'] }] }),
      no('TPieChart', { ...REAIS, title: 'Formas de pagamento', donut: true, slices: [{ name: 'Pix', value: 26100 }, { name: 'Cartão', value: 15400 }, { name: 'Boleto', value: 6730.5 }] }),
      no('TBarChart', { title: 'Clientes por vendedor', x_labels: ['Manhã', 'Noite'], datasets: ['Ana', 'Bruno', 'Carla', 'Daniel', 'Elisa', 'Fábio', 'Gisele', 'Hugo', 'Iara', 'Jonas'].map((name, i) => ({ name, data: [30 - i * 2, 12 + ((i * 7) % 15)] })) }),
    ], { class: 'grade-de-paineis larga' }));

  // Seção 19 do contrato: acréscimos da F3.
  const linhaDaGrade = (id: number, nome: string) => ({ id, cells: { id: String(id), nome, pacote: ['Essencial', 'Completo', 'Exclusivo'][id % 3]! } });
  const NOMES = ['Ana Prado', 'Bruno Reis', 'Carla Nunes', 'Daniel Rosa', 'Elisa Moura', 'Fábio Dutra', 'Gisele Luz', 'Hugo Paes'];
  const TURMAS = [['>>>1', 'Loja'], ['balcao', 'Balcão'], ['###caixa', 'Caixa (sem vaga)'], ['>>>2', 'Escritório'], ['compras', 'Compras'], ['vendas', 'Vendas']];
  const rotulo = (value: string, extra = {}) => [no('TLabel', { value, ...extra })];
  const rodar = (label: string, metodo: string, extra = {}) => no('TButton', { label, action: estatica('ExemploExtras', metodo), ...extra });
  const paginasDoCaderno = ['Dados', 'Pacote', 'Pagamento'].map((title) => ({ title, children: [`Conteúdo de ${title.toLowerCase()}.`] }));
  const extras = () => tela('ExemploExtras', 'Acréscimos',
    no('TAlert', { kind: 'info', closable: true }, ['A entrega de janeiro sai no dia 5.']), no('TAlert', { kind: 'success' }, ['Tudo certo com o seu cadastro.']),
    no('TAlert', { kind: 'warning', closable: true }, ['Faltam ', el('b', ['3 dias']), ' para o fim do prazo.']), no('TAlert', { kind: 'danger', closable: true }, ['A fatura 118 venceu.']),
    no('BootstrapFormBuilder', {
      name: 'form_extras', title: 'Matrícula', expandable: { label: 'Mostrar campos', icon: 'fas:sliders', start_hidden: false },
      pages: [{ title: null, rows: [
        { slots: [rotulo('Cidade'), [no('TEntry', { name: 'cidade', completion_service: estatica('ExemploExtras', 'on_cidade'), delimiter: ',', placeholder: 'Uma ou mais, com vírgula' })], rotulo('Vendedor'), [no('TEntry', { name: 'vendedor', completion: NOMES })]] },
        { slots: [rotulo('Turma'), [no('TCombo', { name: 'turma', items: TURMAS })], rotulo('Outra turma'), [no('TCombo', { name: 'turma_2', items: TURMAS, search: true })]] },
        { slots: [rotulo('Documento'), [no('TEntry', { name: 'documento', mask: '999.999.999-99', value: '123.456.789-01' })], rotulo('Saldo'), rotulo('R$ 1.840,00', { toggle_visibility: true, decoration: 'b' })] },
        { slots: [rotulo('Responsável'), [no('TEntry', { name: 'responsavel' })]], hidden: true },
        { slots: [rotulo('Visitas'), [no('TFieldList', { name: 'visitas', label: 'Visitas', fields: [{ label: 'Dia', field: no('TEntry', { name: 'dia' }) }, { label: 'Hora', field: no('TTime', { name: 'hora' }) }], rows: [{ dia: 'Terça', hora: '08:00' }] })]] },
      ] }],
      actions: [rodar('Mostrar responsável', 'on_mostrar'), rodar('Usar CNPJ', 'on_cnpj'), rodar('Mais duas visitas', 'on_visitas'), rodar('Limpar visitas', 'on_limpar'), rodar('Cancelar pedido', 'on_janela')],
    }),
    el('div', [
      no('TNotebook', { direction: 'left', divisions: [4, 8], pages: paginasDoCaderno }), no('TNotebook', { direction: 'right', divisions: [4, 8], pills: true, pages: paginasDoCaderno }),
      no('TNotebook', { pills: true, pages: paginasDoCaderno }), no('TNotebook', { direction: 'below', pages: paginasDoCaderno }),
    ], { class: 'grade-de-paineis larga' }),
    no('TPanelGroup', { title: 'Clientes', header_actions: [rodar('Incluir', 'on_incluir'), rodar('Trocar o 1', 'on_trocar'), rodar('Tirar o 2', 'on_tirar')] }, [
      { ...no('TDataGrid', { height: 220, columns: [{ name: 'id', label: 'Código', width: 90 }, { name: 'nome', label: 'Nome' }, { name: 'pacote', label: 'Pacote' }], rows: NOMES.map((n, i) => linhaDaGrade(i + 1, n)) }), id: 'grade_extras' },
    ]));
  const janelaDeMotivo = no('TPage', {}, [no('BootstrapFormBuilder', {
    name: 'form_motivo', pages: [{ title: null, rows: [{ slots: [rotulo('Motivo'), [no('TEntry', { name: 'motivo' })]] }] }],
    actions: [no('TButton', { label: 'Confirmar', class: 'btn-primary', close_window: true, action: acao('ExemploExtras', 'on_motivo', { static: true, post: true }) })],
  })]);
  const CIDADES = ['Içara', 'Criciúma', 'Florianópolis', 'Balneário Rincão', 'Forquilhinha', 'Nova Veneza'];
  const semAcento = (v: string) => v.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();

  return {
    ExemploExtras: {
      '': extras, on_cidade: (p) => resposta({ data: CIDADES.filter((c) => semAcento(c).includes(semAcento(txt(p.value)))) }),
      on_mostrar: () => comandos({ command: 'field_state', form: 'form_extras', field: 'responsavel', state: 'show' }),
      on_cnpj: () => comandos({ command: 'change_mask', form: 'form_extras', field: 'documento', mask: '99.999.999/9999-99' }),
      on_visitas: () => comandos({ command: 'field_list', field: 'visitas', op: 'add_rows', rows: 2 }), on_limpar: () => comandos({ command: 'field_list', field: 'visitas', op: 'clear_rows' }),
      on_janela: () => comandos({ command: 'open_window', page: { class: 'TInputDialog', title: 'Cancelar pedido', target: 'window', window: { width: 500 }, tree: janelaDeMotivo } }),
      on_motivo: () => comandos({ command: 'toast', kind: 'success', text: 'Pedido cancelado' }),
      on_incluir: () => comandos({ command: 'grid_row', grid: 'grade_extras', op: 'append', row: linhaDaGrade(9, 'Iara Campos') }),
      on_trocar: () => comandos({ command: 'grid_row', grid: 'grade_extras', op: 'replace', id: 1, row: linhaDaGrade(1, 'Ana Prado Lima') }),
      on_tirar: () => comandos({ command: 'grid_row', grid: 'grade_extras', op: 'remove', id: 2 }),
    },
    ExemploPecas: { '': pecas, on_ver: avisar((p) => txt(p.texto)), on_item: avisar((p) => `Arquivo: ${txt(p.value)}`), on_dia: avisar((p) => `Dia ${txt(p.day)}/${txt(p.month)}/${txt(p.year)}`), on_nota: avisar((p) => `Nota ${txt(p.nota)}`), on_entrar: avisar(() => 'Entrou') },
    ExemploQuadro: {
      '': quadro, on_ver: avisar((p) => `Registro ${txt(p.id)}`), on_excluir: avisar((p) => `Excluir ${txt(p.id)}`), on_item: avisar((p) => `Cartão ${txt(p.id)} em ${txt(p.stage_id)}`), on_etapa: avisar((p) => `Ordem: ${(p.order as string[]).join(', ')}`),
      on_mover: avisar((p) => `${txt(p.source_id)} para ${txt(p.target_id)}`),
    },
    ExemploAgenda: {
      '': agenda, on_eventos: (p) => resposta({ data: EVENTOS.filter((e) => e.start < txt(p.end) && e.end > txt(p.start)) }), on_evento: avisar((p) => `Evento ${txt(p.id)}`), on_dia: avisar((p) => `Dia ${txt(p.date)}`),
      on_vazio: avisar((p) => `${txt(p.group_title)} em ${txt(p.start_time)}`), on_mudar: avisar((p) => `Evento ${txt(p.id)}: ${txt(p.start_time)} a ${txt(p.end_time)}`),
    },
    ExemploGraficos: { '': graficos },
  };
}
