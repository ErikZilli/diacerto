// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
// Liga o nome da classe Python ao componente React. Componente novo entra aqui.
import { TElement } from './base/TElement.tsx';
import { THBox, TPage, TVBox } from './container/caixas.tsx';
import { TNotebook } from './container/TNotebook.tsx';
import { TPanelGroup } from './container/TPanelGroup.tsx';
import { TDataGrid } from './datagrid/TDataGrid.tsx';
import { TPageNavigation } from './datagrid/TPageNavigation.tsx';
import { registrarComponentes } from './Desenho.tsx';
import { TButton } from './form/TButton.tsx';
import { TCombo } from './form/TCombo.tsx';
import { TDate } from './form/TDate.tsx';
import { TEntry } from './form/TEntry.tsx';
import { TForm } from './form/TForm.tsx';
import { THidden } from './form/THidden.tsx';
import { TLabel } from './form/TLabel.tsx';
import { TPassword } from './form/TPassword.tsx';
import { BootstrapDatagridWrapper } from './wrapper/BootstrapDatagridWrapper.tsx';
import { BootstrapFormBuilder } from './wrapper/BootstrapFormBuilder.tsx';

registrarComponentes({
  TPage, TVBox, THBox, TElement, TPanelGroup, TNotebook,
  TForm, BootstrapFormBuilder, TEntry, TPassword, TCombo, TDate, THidden, TButton, TLabel,
  TDataGrid, BootstrapDatagridWrapper, TPageNavigation,
});
