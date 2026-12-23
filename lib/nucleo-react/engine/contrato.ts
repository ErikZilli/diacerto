// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Tipos do contrato entre o Núcleo e o React. A referência é docs/framework/contrato-json.md.

export type Escalar = string | number | boolean | null;

export interface Acao {
  class?: string;
  method?: string;
  params?: Record<string, unknown>;
  static?: boolean;
  post?: boolean;
  register_state?: boolean;
  disabled?: boolean;
}

/** Arrastar, mover e esticar gravam no servidor sem trocar a tela. */
export const GRAVA = { post: true, static: true } as const;

export interface No {
  type: string;
  id?: string;
  // As props de cada componente são tipadas no próprio componente.
  props?: Record<string, unknown>;
  children?: Filho[];
}
export type Filho = No | string | number | null;

export interface Migalha { label: string; action?: Acao | null }

export interface Pagina {
  class: string;
  title?: string | null;
  layout?: 'shell' | 'blank';
  target?: 'window' | null;
  window?: { width?: number | string; height?: number | string };
  /** `adianti_right_panel` abre em uma cortina à direita, sem trocar a tela. */
  container?: string;
  container_width?: number | string;
  breadcrumb?: Migalha[] | null;
  tree: No;
}

export interface Erros { form: string; fields: Record<string, string[]> }

export type ItemDeCombo = [string | number, string];
export type TipoDeAviso = 'show' | 'info' | 'success' | 'warning' | 'error';

export type EstadoDeCampo = 'enable' | 'disable' | 'clear' | 'check_all' | 'check_none' | 'show' | 'hide';

/** Sem `form`, vale o primeiro campo da tela com esse nome. */
export interface ComandoDeLista { command: 'field_list'; form?: string | null; field: string; op: 'add_rows' | 'clear_rows'; start?: number; length?: number; rows?: number }
/** `row` no formato de rows[] do TDataGrid. */
export interface ComandoDeGrade { command: 'grid_row'; grid: string; op: 'append' | 'remove' | 'replace'; id?: string | number; row?: Record<string, unknown> }

export type Comando =
  | { command: 'message'; kind: 'info' | 'warning' | 'error'; text: string; title?: string; action?: Acao | null }
  | { command: 'question'; text: string; title?: string; action_yes?: Acao | null; action_no?: Acao | null; label_yes?: string; label_no?: string }
  | { command: 'toast'; kind: TipoDeAviso; text: string; place?: string; icon?: string | null }
  | { command: 'load_page'; action: Acao; form?: string | null }
  | { command: 'redirect'; url: string }
  | { command: 'reload' }
  | { command: 'send_data'; form: string; data: Record<string, unknown> }
  | { command: 'reload_combo'; form: string; field: string; items: ItemDeCombo[]; default_option?: string | false }
  | { command: 'field_state'; form: string; field: string; state: EstadoDeCampo }
  | { command: 'reload_completion'; form?: string | null; field: string; items: string[] }
  | { command: 'change_mask'; form?: string | null; field: string; mask: string }
  | ComandoDeLista
  | ComandoDeGrade
  | { command: 'insert_content'; form: string; field: string; content: string }
  | { command: 'open_window'; page: Pagina }
  | { command: 'close_window'; class?: string; all?: boolean }
  | { command: 'script'; function: string; args?: unknown[] }
  | { command: 'dump'; title?: string; text: string; time: string };

export interface Resposta {
  version: number;
  request_id?: string;
  page: Pagina | null;
  commands: Comando[];
  errors: Erros | null;
  /** Só em resposta de serviço: busca remota e envio de arquivo. */
  data?: unknown;
  /** Só com login: volta em X-CSRF-Token em todo POST. Muda a cada login. */
  csrf_token?: string;
}

/** Grupo (`items`), tela (`action`) ou outro site (`url`), em qualquer nível. */
export interface ItemDeMenu { label: string; icon?: string; action?: Acao; url?: string; related?: string[]; items?: ItemDeMenu[] }

export interface Avisador { count: number; items: { label: string; text?: string; icon?: string; action: Acao }[]; actions?: { label: string; icon?: string; action: Acao }[] }

export type Rotas = Record<string, { class: string; method?: string }>;

/** Visual da casca. Com `*_switch`, a pessoa escolhe o modo dela. */
export interface Tema {
  main_mode: 'light' | 'dark'; menu_mode: 'light' | 'dark'; main_mode_switch?: boolean; menu_mode_switch?: boolean;
  menu_dark_color?: string; menu_light_color?: string;
  /** Páginas com largura máxima, no meio da tela. */
  /** Diálogos com o ícone grande no meio (`dialogs.use_swal`). */
  centered_dialogs?: boolean;
  box_layout?: boolean;
  /** Sem animação para quem pede menos movimento no sistema. Sem isto elas rodam sempre, como na origem. */
  respect_reduced_motion?: boolean;
  /** CSS próprio da instalação, carregado por último. */
  stylesheet?: string;
}

export interface Casca {
  theme?: Tema;
  app: { name: string };
  company?: { name: string; subtitle?: string };
  home: Acao;
  /** Idioma da pessoa: pt, en, es, fr, de ou it. Vale para os textos fixos da tela. */
  language?: string;
  menu: ItemDeMenu[];
  /** Como a casca se arruma (`template.navbar`). Só vem o que sai do comum. */
  layout?: { master_menu?: boolean; always_collapse?: boolean; only_top_menu?: boolean; page_tabs?: boolean; trace?: boolean; header?: 'hidden'; footer?: 'hidden' };
  /** Botões do topo, antes do nome da pessoa. */
  shortcuts?: { label: string; icon?: string; action: Acao }[];
  menu_note?: string;
  toolbar?: No[];
  /** Faixa embaixo da barra. No computador ela não aparece: o nome no topo já avisa. */
  notice?: { text: string; icon?: string; always?: boolean; action?: { label: string; icon?: string; action: Acao } };
  notifications?: Avisador;
  messages?: Avisador;
  user?: { name: string; email?: string; role?: string; photo?: string; menu?: { label: string; icon?: string; action: Acao }[] };
  footer?: { left?: string; right?: string; items?: No[] };
  /** Endereço curto de cada tela. Sem ela, o endereço é /?class=X. */
  routes?: Rotas;
  csrf_token?: string;
}
