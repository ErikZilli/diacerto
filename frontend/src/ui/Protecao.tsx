import { Component, type ReactNode } from 'react';
import { _t } from '../util/idioma.ts';

/** Uma página com JSON inválido não pode derrubar o menu. */
export class Protecao extends Component<{ children: ReactNode }, { erro: boolean }> {
  override state = { erro: false };
  static getDerivedStateFromError() { return { erro: true }; }
  override render() {
    return this.state.erro ? <p className="cartao cartao-corpo" role="alert">{_t('Não deu para desenhar esta tela. Volte ou escolha outra no menu.')}</p> : this.props.children;
  }
}
