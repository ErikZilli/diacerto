# Mapa de classes: framework PHP de origem -> Núcleo (Python + React)

Gerado a partir do framework de origem (versão 8.7, 195 arquivos, ~45 mil linhas). Cada linha vira uma classe com o MESMO nome e os mesmos métodos públicos. Status: a fazer, em andamento, feito (com teste).

| Fase | Classe | Arquivo de origem | Métodos públicos | Linhas | Destino | Status |
|---|---|---|---|---|---|---|
| F1 | `AdiantiApplicationConfig` | `core/AdiantiApplicationConfig.php` | 5 | 104 | Python (nucleo.core) | a fazer |
| F1 | `AdiantiApplicationLoader` | `core/AdiantiApplicationLoader.php` | 3 | 130 | Python (nucleo.core) | a fazer |
| F1 | `AdiantiClassMap` | `core/AdiantiClassMap.php` | 4 | 231 | Python (nucleo.core) | a fazer |
| F1 | `AdiantiCoreApplication` | `core/AdiantiCoreApplication.php` | 22 | 609 | Python (nucleo.core) | a fazer |
| F1 | `AdiantiCoreLoader` | `core/AdiantiCoreLoader.php` | 5 | 131 | Python (nucleo.core) | a fazer |
| F1 | `AdiantiCoreTranslator` | `core/AdiantiCoreTranslator.php` | 4 | 1143 | Python (nucleo.core) | a fazer |
| F1 | `AdiantiHelpers` | `core/AdiantiHelpers.php` | 1 | 35 | Python (nucleo.core) | a fazer |
| F1 | `AdiantiTemplateParser` | `core/AdiantiTemplateParser.php` | 1 | 82 | Python (nucleo.core) | a fazer |
| F1 | `TConnection` | `database/TConnection.php` | 5 | 318 | Python (nucleo.database) | a fazer |
| F1 | `TCriteria` | `database/TCriteria.php` | 13 | 275 | Python (nucleo.database) | a fazer |
| F1 | `TDatabase` | `database/TDatabase.php` | 17 | 775 | Python (nucleo.database) | a fazer |
| F1 | `TExpression` | `database/TExpression.php` | 1 | 21 | Python (nucleo.database) | a fazer |
| F1 | `TFilter` | `database/TFilter.php` | 5 | 257 | Python (nucleo.database) | a fazer |
| F1 | `TRecord` | `database/TRecord.php` | 85 | 2190 | Python (nucleo.database) | a fazer |
| F1 | `TRepository` | `database/TRepository.php` | 43 | 1160 | Python (nucleo.database) | a fazer |
| F1 | `TSqlDelete` | `database/TSqlDelete.php` | 1 | 46 | Python (nucleo.database) | a fazer |
| F1 | `TSqlInsert` | `database/TSqlInsert.php` | 6 | 176 | Python (nucleo.database) | a fazer |
| F1 | `TSqlMultiInsert` | `database/TSqlMultiInsert.php` | 4 | 113 | Python (nucleo.database) | a fazer |
| F1 | `TSqlSelect` | `database/TSqlSelect.php` | 6 | 364 | Python (nucleo.database) | a fazer |
| F1 | `TSqlStatement` | `database/TSqlStatement.php` | 3 | 57 | Python (nucleo.database) | a fazer |
| F1 | `TSqlUpdate` | `database/TSqlUpdate.php` | 4 | 211 | Python (nucleo.database) | a fazer |
| F1 | `TTransaction` | `database/TTransaction.php` | 18 | 366 | Python (nucleo.database) | a fazer |
| F1 | `AdiantiHttpClient` | `http/AdiantiHttpClient.php` | 1 | 118 | Python (nucleo.http) | a fazer |
| F1 | `AdiantiLoggerInterface` | `log/AdiantiLoggerInterface.php` | 0 | 16 | Python (nucleo.log) | a fazer |
| F1 | `TLogger` | `log/TLogger.php` | 1 | 36 | Python (nucleo.log) | a fazer |
| F1 | `TLoggerHTML` | `log/TLoggerHTML.php` | 1 | 37 | Python (nucleo.log) | a fazer |
| F1 | `TLoggerSTD` | `log/TLoggerSTD.php` | 1 | 31 | Python (nucleo.log) | a fazer |
| F1 | `TLoggerTPL` | `log/TLoggerTPL.php` | 1 | 25 | Python (nucleo.log) | a fazer |
| F1 | `TLoggerTXT` | `log/TLoggerTXT.php` | 1 | 33 | Python (nucleo.log) | a fazer |
| F1 | `TLoggerXML` | `log/TLoggerXML.php` | 1 | 37 | Python (nucleo.log) | a fazer |
| F1 | `AdiantiRegistryInterface` | `registry/AdiantiRegistryInterface.php` | 5 | 20 | Python (nucleo.registry) | a fazer |
| F1 | `TAPCache` | `registry/TAPCache.php` | 5 | 60 | Python (nucleo.registry) | a fazer |
| F1 | `TSession` | `registry/TSession.php` | 9 | 186 | Python (nucleo.registry) | a fazer |
| F1 | `AdiantiStringConversion` | `util/AdiantiStringConversion.php` | 10 | 255 | Python (nucleo.util) | a fazer |
| F1 | `AdiantiTemplateHandler` | `util/AdiantiTemplateHandler.php` | 4 | 268 | Python (nucleo.util) | a fazer |
| F1 | `TCNPJValidator` | `validator/TCNPJValidator.php` | 1 | 109 | Python (nucleo.validator) | a fazer |
| F1 | `TCPFValidator` | `validator/TCPFValidator.php` | 1 | 80 | Python (nucleo.validator) | a fazer |
| F1 | `TEmailValidator` | `validator/TEmailValidator.php` | 1 | 47 | Python (nucleo.validator) | a fazer |
| F1 | `TFieldValidator` | `validator/TFieldValidator.php` | 1 | 22 | Python (nucleo.validator) | a fazer |
| F1 | `TMaxLengthValidator` | `validator/TMaxLengthValidator.php` | 1 | 33 | Python (nucleo.validator) | a fazer |
| F1 | `TMaxValueValidator` | `validator/TMaxValueValidator.php` | 1 | 33 | Python (nucleo.validator) | a fazer |
| F1 | `TMinLengthValidator` | `validator/TMinLengthValidator.php` | 1 | 34 | Python (nucleo.validator) | a fazer |
| F1 | `TMinValueValidator` | `validator/TMinValueValidator.php` | 1 | 34 | Python (nucleo.validator) | a fazer |
| F1 | `TNumericValidator` | `validator/TNumericValidator.php` | 1 | 32 | Python (nucleo.validator) | a fazer |
| F1 | `TRequiredListValidator` | `validator/TRequiredListValidator.php` | 1 | 31 | Python (nucleo.validator) | a fazer |
| F1 | `TRequiredValidator` | `validator/TRequiredValidator.php` | 1 | 38 | Python (nucleo.validator) | a fazer |
| F1 | `TStrippedTextMaxLengthValidator` | `validator/TStrippedTextMaxLengthValidator.php` | 1 | 40 | Python (nucleo.validator) | a fazer |
| F1 | `TStrippedTextMinLengthValidator` | `validator/TStrippedTextMinLengthValidator.php` | 1 | 40 | Python (nucleo.validator) | a fazer |
| F2 | `AdiantiFileSaveTrait` | `base/AdiantiFileSaveTrait.php` | 7 | 694 | Python (nucleo.base) | a fazer |
| F2 | `AdiantiMasterDetailTrait` | `base/AdiantiMasterDetailTrait.php` | 2 | 124 | Python (nucleo.base) | a fazer |
| F2 | `AdiantiStandardCollectionTrait` | `base/AdiantiStandardCollectionTrait.php` | 3 | 428 | Python (nucleo.base) | a fazer |
| F2 | `AdiantiStandardControlTrait` | `base/AdiantiStandardControlTrait.php` | 0 | 53 | Python (nucleo.base) | a fazer |
| F2 | `AdiantiStandardFormListTrait` | `base/AdiantiStandardFormListTrait.php` | 13 | 330 | Python (nucleo.base) | a fazer |
| F2 | `AdiantiStandardFormTrait` | `base/AdiantiStandardFormTrait.php` | 7 | 203 | Python (nucleo.base) | a fazer |
| F2 | `AdiantiStandardListExportTrait` | `base/AdiantiStandardListExportTrait.php` | 4 | 334 | Python (nucleo.base) | a fazer |
| F2 | `AdiantiStandardListTrait` | `base/AdiantiStandardListTrait.php` | 6 | 216 | Python (nucleo.base) | a fazer |
| F2 | `TStandardForm` | `base/TStandardForm.php` | 0 | 20 | Python (nucleo.base) | a fazer |
| F2 | `TStandardFormList` | `base/TStandardFormList.php` | 0 | 29 | Python (nucleo.base) | a fazer |
| F2 | `TStandardList` | `base/TStandardList.php` | 0 | 22 | Python (nucleo.base) | a fazer |
| F2 | `TStandardSeek` | `base/TStandardSeek.php` | 8 | 409 | Python (nucleo.base) | a fazer |
| F2 | `AdiantiController` | `control/AdiantiController.php` | 0 | 14 | Python (nucleo.control) | a fazer |
| F2 | `AdiantiPageControlTrait` | `control/AdiantiPageControlTrait.php` | 7 | 99 | Python (nucleo.control) | a fazer |
| F2 | `TAction` | `control/TAction.php` | 19 | 438 | Python (nucleo.control) | a fazer |
| F2 | `TPage` | `control/TPage.php` | 15 | 251 | Python (nucleo.control) | a fazer |
| F2 | `TWindow` | `control/TWindow.php` | 30 | 319 | Python (nucleo.control) | a fazer |
| F3 | `TElement` | `widget/base/TElement.php` | 38 | 574 | Python (nucleo.widget.base) + React (ui/base) | React pronto (v1, com teste), Python a fazer |
| F3 | `TScript` | `widget/base/TScript.php` | 2 | 54 | Python (nucleo.widget.base) + React (ui/base) | React pronto (v1, com teste), Python a fazer |
| F3 | `TStyle` | `widget/base/TStyle.php` | 11 | 173 | Python (nucleo.widget.base) + React (ui/base) | a fazer |
| F3 | `TExpander` | `widget/container/TExpander.php` | 7 | 122 | Python (nucleo.widget.container) + React (ui/container) | a fazer |
| F3 | `TFrame` | `widget/container/TFrame.php` | 5 | 85 | Python (nucleo.widget.container) + React (ui/container) | a fazer |
| F3 | `THBox` | `widget/container/THBox.php` | 4 | 72 | Python (nucleo.widget.container) + React (ui/container) | React pronto (v1, com teste), Python a fazer |
| F3 | `TJQueryDialog` | `widget/container/TJQueryDialog.php` | 27 | 355 | Python (nucleo.widget.container) + React (ui/container) | a fazer |
| F3 | `TNotebook` | `widget/container/TNotebook.php` | 13 | 280 | Python (nucleo.widget.container) + React (ui/container) | React pronto (v1, com teste), Python a fazer |
| F3 | `TPageFrame` | `widget/container/TPageFrame.php` | 8 | 117 | Python (nucleo.widget.container) + React (ui/container) | a fazer |
| F3 | `TPageWrapper` | `widget/container/TPageWrapper.php` | 8 | 126 | Python (nucleo.widget.container) + React (ui/container) | a fazer |
| F3 | `TPanel` | `widget/container/TPanel.php` | 5 | 93 | Python (nucleo.widget.container) + React (ui/container) | a fazer |
| F3 | `TPanelGroup` | `widget/container/TPanelGroup.php` | 11 | 214 | Python (nucleo.widget.container) + React (ui/container) | React pronto (v1, com teste), Python a fazer |
| F3 | `TScroll` | `widget/container/TScroll.php` | 5 | 90 | Python (nucleo.widget.container) + React (ui/container) | a fazer |
| F3 | `TTable` | `widget/container/TTable.php` | 6 | 180 | Python (nucleo.widget.container) + React (ui/container) | a fazer |
| F3 | `TTableCell` | `widget/container/TTableCell.php` | 1 | 27 | Python (nucleo.widget.container) + React (ui/container) | a fazer |
| F3 | `TTableRow` | `widget/container/TTableRow.php` | 4 | 82 | Python (nucleo.widget.container) + React (ui/container) | a fazer |
| F3 | `TVBox` | `widget/container/TVBox.php` | 4 | 73 | Python (nucleo.widget.container) + React (ui/container) | React pronto (v1, com teste), Python a fazer |
| F3 | `TDataGrid` | `widget/datagrid/TDataGrid.php` | 60 | 1934 | Python (nucleo.widget.datagrid) + React (ui/datagrid) | React parcial (faltam edição na célula, grupos, popover e busca), Python a fazer |
| F3 | `TDataGridAction` | `widget/datagrid/TDataGridAction.php` | 21 | 282 | Python (nucleo.widget.datagrid) + React (ui/datagrid) | React pronto (v1, com teste), Python a fazer |
| F3 | `TDataGridActionGroup` | `widget/datagrid/TDataGridActionGroup.php` | 9 | 106 | Python (nucleo.widget.datagrid) + React (ui/datagrid) | a fazer |
| F3 | `TDataGridColumn` | `widget/datagrid/TDataGridColumn.php` | 39 | 464 | Python (nucleo.widget.datagrid) + React (ui/datagrid) | React parcial (faltam edição e busca na coluna), Python a fazer |
| F3 | `TPageNavigation` | `widget/datagrid/TPageNavigation.php` | 16 | 385 | Python (nucleo.widget.datagrid) + React (ui/datagrid) | React pronto (v1, com teste), Python a fazer |
| F3 | `TAlert` | `widget/dialog/TAlert.php` | 1 | 42 | Python (nucleo.widget.dialog) + React (ui/dialog) | a fazer |
| F3 | `TInputDialog` | `widget/dialog/TInputDialog.php` | 1 | 134 | Python (nucleo.widget.dialog) + React (ui/dialog) | a fazer |
| F3 | `TMessage` | `widget/dialog/TMessage.php` | 1 | 66 | Python (nucleo.widget.dialog) + React (ui/dialog) | React pronto (v1, com teste), Python a fazer |
| F3 | `TQuestion` | `widget/dialog/TQuestion.php` | 1 | 60 | Python (nucleo.widget.dialog) + React (ui/dialog) | React pronto (v1, com teste), Python a fazer |
| F3 | `TToast` | `widget/dialog/TToast.php` | 1 | 39 | Python (nucleo.widget.dialog) + React (ui/dialog) | React pronto (v1, com teste), Python a fazer |
| F3 | `AdiantiFormInterface` | `widget/form/AdiantiFormInterface.php` | 12 | 28 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `AdiantiWidgetInterface` | `widget/form/AdiantiWidgetInterface.php` | 5 | 21 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TArrowStep` | `widget/form/TArrowStep.php` | 37 | 627 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TBarCodeInputReader` | `widget/form/TBarCodeInputReader.php` | 4 | 116 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TButton` | `widget/form/TButton.php` | 14 | 254 | Python (nucleo.widget.form) + React (ui/form) | React pronto (v1, com teste), Python a fazer |
| F3 | `TCheckButton` | `widget/form/TCheckButton.php` | 5 | 127 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TCheckGroup` | `widget/form/TCheckGroup.php` | 23 | 494 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TCheckList` | `widget/form/TCheckList.php` | 30 | 484 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TColor` | `widget/form/TColor.php` | 10 | 226 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TCombo` | `widget/form/TCombo.php` | 19 | 431 | Python (nucleo.widget.form) + React (ui/form) | React parcial (falta `search`), Python a fazer |
| F3 | `TDate` | `widget/form/TDate.php` | 17 | 301 | Python (nucleo.widget.form) + React (ui/form) | React pronto (v1, com teste), Python a fazer |
| F3 | `TDateTime` | `widget/form/TDateTime.php` | 13 | 280 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TEntry` | `widget/form/TEntry.php` | 20 | 506 | Python (nucleo.widget.form) + React (ui/form) | React parcial (faltam `exit_on_enter` e voz), Python a fazer |
| F3 | `TField` | `widget/form/TField.php` | 35 | 481 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TFieldList` | `widget/form/TFieldList.php` | 37 | 905 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TFile` | `widget/form/TFile.php` | 21 | 403 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TForm` | `widget/form/TForm.php` | 30 | 548 | Python (nucleo.widget.form) + React (ui/form) | React pronto (v1, com teste), Python a fazer |
| F3 | `TFormSeparator` | `widget/form/TFormSeparator.php` | 4 | 78 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `THidden` | `widget/form/THidden.php` | 3 | 67 | Python (nucleo.widget.form) + React (ui/form) | React pronto (v1, com teste), Python a fazer |
| F3 | `THtmlEditor` | `widget/form/THtmlEditor.php` | 16 | 258 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TIcon` | `widget/form/TIcon.php` | 1 | 37 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TImageCapture` | `widget/form/TImageCapture.php` | 1 | 26 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TImageCropper` | `widget/form/TImageCropper.php` | 21 | 460 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TLabel` | `widget/form/TLabel.php` | 11 | 225 | Python (nucleo.widget.form) + React (ui/form) | React pronto (v1, com teste), Python a fazer |
| F3 | `TLikertScale` | `widget/form/TLikertScale.php` | 14 | 299 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TModalForm` | `widget/form/TModalForm.php` | 26 | 404 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TMultiCombo` | `widget/form/TMultiCombo.php` | 6 | 108 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TMultiEntry` | `widget/form/TMultiEntry.php` | 10 | 237 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TMultiFile` | `widget/form/TMultiFile.php` | 18 | 350 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TMultiSearch` | `widget/form/TMultiSearch.php` | 16 | 316 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TNumeric` | `widget/form/TNumeric.php` | 2 | 32 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TPassword` | `widget/form/TPassword.php` | 8 | 212 | Python (nucleo.widget.form) + React (ui/form) | React pronto (v1, com teste), Python a fazer |
| F3 | `TQRCodeInputReader` | `widget/form/TQRCodeInputReader.php` | 4 | 116 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TRadioButton` | `widget/form/TRadioButton.php` | 2 | 60 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TRadioGroup` | `widget/form/TRadioGroup.php` | 22 | 489 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TSeekButton` | `widget/form/TSeekButton.php` | 14 | 298 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TSelect` | `widget/form/TSelect.php` | 20 | 411 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TSignaturePad` | `widget/form/TSignaturePad.php` | 10 | 281 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TSlider` | `widget/form/TSlider.php` | 5 | 108 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TSortList` | `widget/form/TSortList.php` | 18 | 364 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TSpinner` | `widget/form/TSpinner.php` | 10 | 224 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TText` | `widget/form/TText.php` | 11 | 241 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TTime` | `widget/form/TTime.php` | 9 | 179 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TUniqueSearch` | `widget/form/TUniqueSearch.php` | 5 | 76 | Python (nucleo.widget.form) + React (ui/form) | a fazer |
| F3 | `TMenu` | `widget/menu/TMenu.php` | 5 | 168 | Python (nucleo.widget.menu) + React (ui/menu) | a fazer |
| F3 | `TMenuBar` | `widget/menu/TMenuBar.php` | 3 | 81 | Python (nucleo.widget.menu) + React (ui/menu) | a fazer |
| F3 | `TMenuItem` | `widget/menu/TMenuItem.php` | 17 | 287 | Python (nucleo.widget.menu) + React (ui/menu) | a fazer |
| F3 | `TMenuParser` | `widget/menu/TMenuParser.php` | 5 | 195 | Python (nucleo.widget.menu) + React (ui/menu) | a fazer |
| F3 | `AdiantiDatabaseWidgetTrait` | `widget/wrapper/AdiantiDatabaseWidgetTrait.php` | 2 | 163 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | a fazer |
| F3 | `TDBArrowStep` | `widget/wrapper/TDBArrowStep.php` | 3 | 72 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | a fazer |
| F3 | `TDBCheckGroup` | `widget/wrapper/TDBCheckGroup.php` | 2 | 64 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | a fazer |
| F3 | `TDBCheckList` | `widget/wrapper/TDBCheckList.php` | 2 | 87 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | a fazer |
| F3 | `TDBCombo` | `widget/wrapper/TDBCombo.php` | 2 | 65 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | a fazer |
| F3 | `TDBEntry` | `widget/wrapper/TDBEntry.php` | 6 | 137 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | a fazer |
| F3 | `TDBMultiCombo` | `widget/wrapper/TDBMultiCombo.php` | 7 | 127 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | a fazer |
| F3 | `TDBMultiSearch` | `widget/wrapper/TDBMultiSearch.php` | 11 | 407 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | a fazer |
| F3 | `TDBRadioGroup` | `widget/wrapper/TDBRadioGroup.php` | 2 | 64 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | a fazer |
| F3 | `TDBSeekButton` | `widget/wrapper/TDBSeekButton.php` | 6 | 141 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | a fazer |
| F3 | `TDBSelect` | `widget/wrapper/TDBSelect.php` | 2 | 65 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | a fazer |
| F3 | `TDBSortList` | `widget/wrapper/TDBSortList.php` | 1 | 43 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | a fazer |
| F3 | `TDBUniqueSearch` | `widget/wrapper/TDBUniqueSearch.php` | 5 | 129 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | a fazer |
| F3 | `TQuickForm` | `widget/wrapper/TQuickForm.php` | 20 | 425 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | a fazer |
| F3 | `TQuickGrid` | `widget/wrapper/TQuickGrid.php` | 2 | 74 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | a fazer |
| F3 | `TQuickNotebookForm` | `widget/wrapper/TQuickNotebookForm.php` | 6 | 111 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | a fazer |
| F3 | `BootstrapDatagridWrapper` | `wrapper/BootstrapDatagridWrapper.php` | 6 | 94 | Python (nucleo.wrapper) + React (ui/wrapper) | React pronto (v1, com teste), Python a fazer |
| F3 | `BootstrapFormBuilder` | `wrapper/BootstrapFormBuilder.php` | 53 | 1110 | Python (nucleo.wrapper) + React (ui/wrapper) | React pronto (v1, com teste), Python a fazer |
| F3 | `BootstrapFormWrapper` | `wrapper/BootstrapFormWrapper.php` | 17 | 305 | Python (nucleo.wrapper) + React (ui/wrapper) | a fazer |
| F3 | `BootstrapNotebookWrapper` | `wrapper/BootstrapNotebookWrapper.php` | 6 | 149 | Python (nucleo.wrapper) + React (ui/wrapper) | a fazer |
| F4 | `AdiantiAutocompleteService` | `service/AdiantiAutocompleteService.php` | 1 | 112 | Python (nucleo.service) | a fazer |
| F4 | `AdiantiJob` | `service/AdiantiJob.php` | 0 | 14 | Python (nucleo.service) | a fazer |
| F4 | `AdiantiMultiSearchService` | `service/AdiantiMultiSearchService.php` | 1 | 172 | Python (nucleo.service) | a fazer |
| F4 | `AdiantiRecordService` | `service/AdiantiRecordService.php` | 7 | 248 | Python (nucleo.service) | a fazer |
| F4 | `AdiantiRestService` | `service/AdiantiRestService.php` | 0 | 14 | Python (nucleo.service) | a fazer |
| F4 | `AdiantiUploaderService` | `service/AdiantiUploaderService.php` | 3 | 165 | Python (nucleo.service) | a fazer |
| F4 | `TBarChart` | `widget/chart/TBarChart.php` | 6 | 107 | Python (nucleo.widget.chart) + React (ui/chart) | a fazer |
| F4 | `TChartBase` | `widget/chart/TChartBase.php` | 10 | 136 | Python (nucleo.widget.chart) + React (ui/chart) | a fazer |
| F4 | `TLineChart` | `widget/chart/TLineChart.php` | 4 | 87 | Python (nucleo.widget.chart) + React (ui/chart) | a fazer |
| F4 | `TNumericIndicator` | `widget/chart/TNumericIndicator.php` | 4 | 72 | Python (nucleo.widget.chart) + React (ui/chart) | a fazer |
| F4 | `TPieChart` | `widget/chart/TPieChart.php` | 3 | 72 | Python (nucleo.widget.chart) + React (ui/chart) | a fazer |
| F4 | `THtmlRenderer` | `widget/template/THtmlRenderer.php` | 10 | 401 | Python (nucleo.widget.template) + React (ui/template) | a fazer |
| F4 | `TActionLink` | `widget/util/TActionLink.php` | 7 | 123 | Python (nucleo.widget.util) + React (ui/util) | a fazer |
| F4 | `TBarcodeDisplay` | `widget/util/TBarcodeDisplay.php` | 6 | 102 | Python (nucleo.widget.util) + React (ui/util) | a fazer |
| F4 | `TBreadCrumb` | `widget/util/TBreadCrumb.php` | 4 | 94 | Python (nucleo.widget.util) + React (ui/util) | a fazer |
| F4 | `TCalendar` | `widget/util/TCalendar.php` | 10 | 219 | Python (nucleo.widget.util) + React (ui/util) | a fazer |
| F4 | `TCardView` | `widget/util/TCardView.php` | 34 | 688 | Python (nucleo.widget.util) + React (ui/util) | a fazer |
| F4 | `TDropDown` | `widget/util/TDropDown.php` | 13 | 312 | Python (nucleo.widget.util) + React (ui/util) | a fazer |
| F4 | `TExceptionView` | `widget/util/TExceptionView.php` | 0 | 95 | Python (nucleo.widget.util) + React (ui/util) | a fazer |
| F4 | `TFullCalendar` | `widget/util/TFullCalendar.php` | 25 | 358 | Python (nucleo.widget.util) + React (ui/util) | a fazer |
| F4 | `TGantt` | `widget/util/TGantt.php` | 35 | 1211 | Python (nucleo.widget.util) + React (ui/util) | a fazer |
| F4 | `THyperLink` | `widget/util/THyperLink.php` | 1 | 47 | Python (nucleo.widget.util) + React (ui/util) | a fazer |
| F4 | `TIconView` | `widget/util/TIconView.php` | 12 | 404 | Python (nucleo.widget.util) + React (ui/util) | a fazer |
| F4 | `TImage` | `widget/util/TImage.php` | 1 | 144 | Python (nucleo.widget.util) + React (ui/util) | a fazer |
| F4 | `TKanban` | `widget/util/TKanban.php` | 24 | 688 | Python (nucleo.widget.util) + React (ui/util) | a fazer |
| F4 | `TMiniLoader` | `widget/util/TMiniLoader.php` | 1 | 51 | Python (nucleo.widget.util) + React (ui/util) | a fazer |
| F4 | `TPageStep` | `widget/util/TPageStep.php` | 3 | 95 | Python (nucleo.widget.util) + React (ui/util) | a fazer |
| F4 | `TPillBar` | `widget/util/TPillBar.php` | 4 | 121 | Python (nucleo.widget.util) + React (ui/util) | a fazer |
| F4 | `TProgressBar` | `widget/util/TProgressBar.php` | 5 | 81 | Python (nucleo.widget.util) + React (ui/util) | a fazer |
| F4 | `TQRCodeDisplay` | `widget/util/TQRCodeDisplay.php` | 5 | 76 | Python (nucleo.widget.util) + React (ui/util) | a fazer |
| F4 | `TSourceCode` | `widget/util/TSourceCode.php` | 7 | 163 | Python (nucleo.widget.util) + React (ui/util) | a fazer |
| F4 | `TTextDisplay` | `widget/util/TTextDisplay.php` | 9 | 175 | Python (nucleo.widget.util) + React (ui/util) | a fazer |
| F4 | `TTimeline` | `widget/util/TTimeline.php` | 10 | 370 | Python (nucleo.widget.util) + React (ui/util) | a fazer |
| F4 | `TTreeView` | `widget/util/TTreeView.php` | 8 | 166 | Python (nucleo.widget.util) + React (ui/util) | a fazer |
| F4 | `TXMLBreadCrumb` | `widget/util/TXMLBreadCrumb.php` | 2 | 59 | Python (nucleo.widget.util) + React (ui/util) | a fazer |

Total: 195 classes.
