// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
// Liga o nome da classe Python ao componente React. Componente novo entra aqui.
import { TElement } from './base/TElement.tsx';
import { THBox, TPage, TVBox } from './container/caixas.tsx';
import { TExpander, TFrame, TPageFrame, TPanel, TScroll, TTable, TTableCell, TTableRow } from './container/recipientes.tsx';
import { TNotebook } from './container/TNotebook.tsx';
import { TPanelGroup } from './container/TPanelGroup.tsx';
import { TDataGrid } from './datagrid/TDataGrid.tsx';
import { TPageNavigation } from './datagrid/TPageNavigation.tsx';
import { registrarComponentes } from './Desenho.tsx';
import { TFile, TMultiFile } from './form/arquivos.tsx';
import { TDate, TDateTime, TTime } from './form/datas.tsx';
import { TCheckButton, TCheckGroup, TCombo, TMultiCombo, TMultiEntry, TMultiSearch, TRadioGroup, TSelect, TUniqueSearch } from './form/escolhas.tsx';
import { TArrowStep, TCheckList, TSortList } from './form/listas.tsx';
import { TButton } from './form/TButton.tsx';
import { TEntry, TNumeric } from './form/TEntry.tsx';
import { CampoDeIcone, TColor, TFormSeparator, TSeekButton, TSlider, TSpinner, TText } from './form/textos.tsx';
import { TFieldList } from './form/TFieldList.tsx';
import { TForm } from './form/TForm.tsx';
import { THidden } from './form/THidden.tsx';
import { THtmlEditor } from './form/THtmlEditor.tsx';
import { TLabel } from './form/TLabel.tsx';
import { TPassword } from './form/TPassword.tsx';
import { TMenu, TMenuBar, TMenuItem } from './menu/menus.tsx';
import { BootstrapDatagridWrapper } from './wrapper/BootstrapDatagridWrapper.tsx';
import { BootstrapFormBuilder } from './wrapper/BootstrapFormBuilder.tsx';

registrarComponentes({
  TPage, TVBox, THBox, TElement, TPanelGroup, TNotebook,
  TExpander, TFrame, TPanel, TScroll, TTable, TTableRow, TTableCell, TPageFrame, TMenu, TMenuBar, TMenuItem,
  TForm, BootstrapFormBuilder, TEntry, TPassword, TCombo, TDate, THidden, TButton, TLabel,
  TCheckButton, TCheckGroup, TRadioGroup, TSelect, TMultiCombo, TMultiEntry, TMultiSearch, TUniqueSearch, TSeekButton, TNumeric, TSpinner, TSlider,
  TText, THtmlEditor, TTime, TDateTime, TColor, TIcon: CampoDeIcone, TFile, TMultiFile, TFieldList, TFormSeparator, TArrowStep, TSortList, TCheckList,
  TDataGrid, BootstrapDatagridWrapper, TPageNavigation,
});
