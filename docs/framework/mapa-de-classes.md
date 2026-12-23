# Mapa de classes: framework PHP de origem -> Núcleo (Python + React)

Gerado a partir do framework de origem (versão 8.7, 195 arquivos, ~45 mil linhas). Cada linha vira uma classe com o MESMO nome e os mesmos métodos públicos. Status: a fazer, em andamento, feito (com teste).

| Fase | Classe | Arquivo de origem | Métodos públicos | Linhas | Destino | Status |
|---|---|---|---|---|---|---|
| F1 | `AdiantiApplicationConfig` | `core/AdiantiApplicationConfig.php` | 5 | 104 | Python (nucleo.core) | pronto (com teste) |
| F1 | `AdiantiApplicationLoader` | `core/AdiantiApplicationLoader.php` | 3 | 130 | Python (nucleo.core) | pronto (com teste) |
| F1 | `AdiantiClassMap` | `core/AdiantiClassMap.php` | 4 | 231 | Python (nucleo.core) | pronto (com teste) |
| F1 | `AdiantiCoreApplication` | `core/AdiantiCoreApplication.php` | 22 | 609 | Python (nucleo.core) | pronto (com teste) |
| F1 | `AdiantiCoreLoader` | `core/AdiantiCoreLoader.php` | 5 | 131 | Python (nucleo.core) | pronto (com teste) |
| F1 | `AdiantiCoreTranslator` | `core/AdiantiCoreTranslator.php` | 4 | 1143 | Python (nucleo.core) | pronto (com teste) |
| F1 | `AdiantiHelpers` | `core/AdiantiHelpers.php` | 1 | 35 | Python (nucleo.core) | pronto (com teste) |
| F1 | `AdiantiTemplateParser` | `core/AdiantiTemplateParser.php` | 1 | 82 | Python (nucleo.core) | pronto (com teste) |
| F1 | `TConnection` | `database/TConnection.php` | 5 | 318 | Python (nucleo.database) | pronto (com teste) |
| F1 | `TCriteria` | `database/TCriteria.php` | 13 | 275 | Python (nucleo.database) | pronto (com teste) |
| F1 | `TDatabase` | `database/TDatabase.php` | 17 | 775 | Python (nucleo.database) | pronto (com teste) |
| F1 | `TExpression` | `database/TExpression.php` | 1 | 21 | Python (nucleo.database) | pronto (com teste) |
| F1 | `TFilter` | `database/TFilter.php` | 5 | 257 | Python (nucleo.database) | pronto (com teste) |
| F1 | `TRecord` | `database/TRecord.php` | 85 | 2190 | Python (nucleo.database) | pronto (com teste) |
| F1 | `TRepository` | `database/TRepository.php` | 43 | 1160 | Python (nucleo.database) | pronto (com teste) |
| F1 | `TSqlDelete` | `database/TSqlDelete.php` | 1 | 46 | Python (nucleo.database) | pronto (com teste) |
| F1 | `TSqlInsert` | `database/TSqlInsert.php` | 6 | 176 | Python (nucleo.database) | pronto (com teste) |
| F1 | `TSqlMultiInsert` | `database/TSqlMultiInsert.php` | 4 | 113 | Python (nucleo.database) | pronto (com teste) |
| F1 | `TSqlSelect` | `database/TSqlSelect.php` | 6 | 364 | Python (nucleo.database) | pronto (com teste) |
| F1 | `TSqlStatement` | `database/TSqlStatement.php` | 3 | 57 | Python (nucleo.database) | pronto (com teste) |
| F1 | `TSqlUpdate` | `database/TSqlUpdate.php` | 4 | 211 | Python (nucleo.database) | pronto (com teste) |
| F1 | `TTransaction` | `database/TTransaction.php` | 18 | 366 | Python (nucleo.database) | pronto (com teste) |
| F1 | `AdiantiHttpClient` | `http/AdiantiHttpClient.php` | 1 | 118 | Python (nucleo.http) | pronto (com teste) |
| F1 | `AdiantiLoggerInterface` | `log/AdiantiLoggerInterface.php` | 0 | 16 | Python (nucleo.log) | pronto (com teste) |
| F1 | `TLogger` | `log/TLogger.php` | 1 | 36 | Python (nucleo.log) | pronto (com teste) |
| F1 | `TLoggerHTML` | `log/TLoggerHTML.php` | 1 | 37 | Python (nucleo.log) | pronto (com teste) |
| F1 | `TLoggerSTD` | `log/TLoggerSTD.php` | 1 | 31 | Python (nucleo.log) | pronto (com teste) |
| F1 | `TLoggerTPL` | `log/TLoggerTPL.php` | 1 | 25 | Python (nucleo.log) | pronto (com teste) |
| F1 | `TLoggerTXT` | `log/TLoggerTXT.php` | 1 | 33 | Python (nucleo.log) | pronto (com teste) |
| F1 | `TLoggerXML` | `log/TLoggerXML.php` | 1 | 37 | Python (nucleo.log) | pronto (com teste) |
| F1 | `AdiantiRegistryInterface` | `registry/AdiantiRegistryInterface.php` | 5 | 20 | Python (nucleo.registry) | pronto (com teste) |
| F1 | `TAPCache` | `registry/TAPCache.php` | 5 | 60 | Python (nucleo.registry) | pronto (com teste) |
| F1 | `TSession` | `registry/TSession.php` | 9 | 186 | Python (nucleo.registry) | pronto (com teste) |
| F1 | `AdiantiStringConversion` | `util/AdiantiStringConversion.php` | 10 | 255 | Python (nucleo.util) | pronto (com teste) |
| F1 | `AdiantiTemplateHandler` | `util/AdiantiTemplateHandler.php` | 4 | 268 | Python (nucleo.util) | pronto (com teste) |
| F1 | `TCNPJValidator` | `validator/TCNPJValidator.php` | 1 | 109 | Python (nucleo.validator) | pronto (com teste) |
| F1 | `TCPFValidator` | `validator/TCPFValidator.php` | 1 | 80 | Python (nucleo.validator) | pronto (com teste) |
| F1 | `TEmailValidator` | `validator/TEmailValidator.php` | 1 | 47 | Python (nucleo.validator) | pronto (com teste) |
| F1 | `TFieldValidator` | `validator/TFieldValidator.php` | 1 | 22 | Python (nucleo.validator) | pronto (com teste) |
| F1 | `TMaxLengthValidator` | `validator/TMaxLengthValidator.php` | 1 | 33 | Python (nucleo.validator) | pronto (com teste) |
| F1 | `TMaxValueValidator` | `validator/TMaxValueValidator.php` | 1 | 33 | Python (nucleo.validator) | pronto (com teste) |
| F1 | `TMinLengthValidator` | `validator/TMinLengthValidator.php` | 1 | 34 | Python (nucleo.validator) | pronto (com teste) |
| F1 | `TMinValueValidator` | `validator/TMinValueValidator.php` | 1 | 34 | Python (nucleo.validator) | pronto (com teste) |
| F1 | `TNumericValidator` | `validator/TNumericValidator.php` | 1 | 32 | Python (nucleo.validator) | pronto (com teste) |
| F1 | `TRequiredListValidator` | `validator/TRequiredListValidator.php` | 1 | 31 | Python (nucleo.validator) | pronto (com teste) |
| F1 | `TRequiredValidator` | `validator/TRequiredValidator.php` | 1 | 38 | Python (nucleo.validator) | pronto (com teste) |
| F1 | `TStrippedTextMaxLengthValidator` | `validator/TStrippedTextMaxLengthValidator.php` | 1 | 40 | Python (nucleo.validator) | pronto (com teste) |
| F1 | `TStrippedTextMinLengthValidator` | `validator/TStrippedTextMinLengthValidator.php` | 1 | 40 | Python (nucleo.validator) | pronto (com teste) |
| F2 | `AdiantiFileSaveTrait` | `base/AdiantiFileSaveTrait.php` | 7 | 694 | Python (nucleo.base) | pronto (com teste) |
| F2 | `AdiantiMasterDetailTrait` | `base/AdiantiMasterDetailTrait.php` | 2 | 124 | Python (nucleo.base) | pronto (com teste) |
| F2 | `AdiantiStandardCollectionTrait` | `base/AdiantiStandardCollectionTrait.php` | 3 | 428 | Python (nucleo.base) | pronto (com teste) |
| F2 | `AdiantiStandardControlTrait` | `base/AdiantiStandardControlTrait.php` | 0 | 53 | Python (nucleo.base) | pronto (com teste) |
| F2 | `AdiantiStandardFormListTrait` | `base/AdiantiStandardFormListTrait.php` | 13 | 330 | Python (nucleo.base) | pronto (com teste) |
| F2 | `AdiantiStandardFormTrait` | `base/AdiantiStandardFormTrait.php` | 7 | 203 | Python (nucleo.base) | pronto (com teste) |
| F2 | `AdiantiStandardListExportTrait` | `base/AdiantiStandardListExportTrait.php` | 4 | 334 | Python (nucleo.base) | pronto (com teste) |
| F2 | `AdiantiStandardListTrait` | `base/AdiantiStandardListTrait.php` | 6 | 216 | Python (nucleo.base) | pronto (com teste) |
| F2 | `TStandardForm` | `base/TStandardForm.php` | 0 | 20 | Python (nucleo.base) | pronto (com teste) |
| F2 | `TStandardFormList` | `base/TStandardFormList.php` | 0 | 29 | Python (nucleo.base) | pronto (com teste) |
| F2 | `TStandardList` | `base/TStandardList.php` | 0 | 22 | Python (nucleo.base) | pronto (com teste) |
| F2 | `TStandardSeek` | `base/TStandardSeek.php` | 8 | 409 | Python (nucleo.base) | pronto (com teste) |
| F2 | `AdiantiController` | `control/AdiantiController.php` | 0 | 14 | Python (nucleo.control) | pronto (com teste) |
| F2 | `AdiantiPageControlTrait` | `control/AdiantiPageControlTrait.php` | 7 | 99 | Python (nucleo.control) | pronto (com teste) |
| F2 | `TAction` | `control/TAction.php` | 19 | 438 | Python (nucleo.control) | pronto (com teste) |
| F2 | `TPage` | `control/TPage.php` | 15 | 251 | Python (nucleo.control) | pronto (com teste) |
| F2 | `TWindow` | `control/TWindow.php` | 30 | 319 | Python (nucleo.control) | pronto (com teste) |
| F3 | `TElement` | `widget/base/TElement.php` | 38 | 574 | Python (nucleo.widget.base) + React (ui/base) | pronto (com teste) |
| F3 | `TScript` | `widget/base/TScript.php` | 2 | 54 | Python (nucleo.widget.base) + React (ui/base) | pronto (com teste) |
| F3 | `TStyle` | `widget/base/TStyle.php` | 11 | 173 | Python (nucleo.widget.base) + React (ui/base) | pronto (com teste) |
| F3 | `TExpander` | `widget/container/TExpander.php` | 7 | 122 | Python (nucleo.widget.container) + React (ui/container) | pronto (com teste) |
| F3 | `TFrame` | `widget/container/TFrame.php` | 5 | 85 | Python (nucleo.widget.container) + React (ui/container) | pronto (com teste) |
| F3 | `THBox` | `widget/container/THBox.php` | 4 | 72 | Python (nucleo.widget.container) + React (ui/container) | pronto (com teste) |
| F3 | `TJQueryDialog` | `widget/container/TJQueryDialog.php` | 27 | 355 | Python (nucleo.widget.container) + React (ui/container) | pronto (com teste) |
| F3 | `TNotebook` | `widget/container/TNotebook.php` | 13 | 280 | Python (nucleo.widget.container) + React (ui/container) | pronto (com teste) |
| F3 | `TPageFrame` | `widget/container/TPageFrame.php` | 8 | 117 | Python (nucleo.widget.container) + React (ui/container) | pronto (com teste) |
| F3 | `TPageWrapper` | `widget/container/TPageWrapper.php` | 8 | 126 | Python (nucleo.widget.container) + React (ui/container) | pronto (com teste) |
| F3 | `TPanel` | `widget/container/TPanel.php` | 5 | 93 | Python (nucleo.widget.container) + React (ui/container) | pronto (com teste) |
| F3 | `TPanelGroup` | `widget/container/TPanelGroup.php` | 11 | 214 | Python (nucleo.widget.container) + React (ui/container) | pronto (com teste) |
| F3 | `TScroll` | `widget/container/TScroll.php` | 5 | 90 | Python (nucleo.widget.container) + React (ui/container) | pronto (com teste) |
| F3 | `TTable` | `widget/container/TTable.php` | 6 | 180 | Python (nucleo.widget.container) + React (ui/container) | pronto (com teste) |
| F3 | `TTableCell` | `widget/container/TTableCell.php` | 1 | 27 | Python (nucleo.widget.container) + React (ui/container) | pronto (com teste) |
| F3 | `TTableRow` | `widget/container/TTableRow.php` | 4 | 82 | Python (nucleo.widget.container) + React (ui/container) | pronto (com teste) |
| F3 | `TVBox` | `widget/container/TVBox.php` | 4 | 73 | Python (nucleo.widget.container) + React (ui/container) | pronto (com teste) |
| F3 | `TDataGrid` | `widget/datagrid/TDataGrid.php` | 60 | 1934 | Python (nucleo.widget.datagrid) + React (ui/datagrid) | pronto (com teste) |
| F3 | `TDataGridAction` | `widget/datagrid/TDataGridAction.php` | 21 | 282 | Python (nucleo.widget.datagrid) + React (ui/datagrid) | pronto (com teste) |
| F3 | `TDataGridActionGroup` | `widget/datagrid/TDataGridActionGroup.php` | 9 | 106 | Python (nucleo.widget.datagrid) + React (ui/datagrid) | pronto (com teste) |
| F3 | `TDataGridColumn` | `widget/datagrid/TDataGridColumn.php` | 39 | 464 | Python (nucleo.widget.datagrid) + React (ui/datagrid) | pronto (com teste) |
| F3 | `TPageNavigation` | `widget/datagrid/TPageNavigation.php` | 16 | 385 | Python (nucleo.widget.datagrid) + React (ui/datagrid) | pronto (com teste) |
| F3 | `TAlert` | `widget/dialog/TAlert.php` | 1 | 42 | Python (nucleo.widget.dialog) + React (ui/dialog) | pronto (com teste) |
| F3 | `TInputDialog` | `widget/dialog/TInputDialog.php` | 1 | 134 | Python (nucleo.widget.dialog) + React (ui/dialog) | pronto (com teste) |
| F3 | `TMessage` | `widget/dialog/TMessage.php` | 1 | 66 | Python (nucleo.widget.dialog) + React (ui/dialog) | pronto (com teste) |
| F3 | `TQuestion` | `widget/dialog/TQuestion.php` | 1 | 60 | Python (nucleo.widget.dialog) + React (ui/dialog) | pronto (com teste) |
| F3 | `TToast` | `widget/dialog/TToast.php` | 1 | 39 | Python (nucleo.widget.dialog) + React (ui/dialog) | pronto (com teste) |
| F3 | `AdiantiFormInterface` | `widget/form/AdiantiFormInterface.php` | 12 | 28 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `AdiantiWidgetInterface` | `widget/form/AdiantiWidgetInterface.php` | 5 | 21 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TArrowStep` | `widget/form/TArrowStep.php` | 37 | 627 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TBarCodeInputReader` | `widget/form/TBarCodeInputReader.php` | 4 | 116 | Python (nucleo.widget.form) + React (ui/form) | depois (câmera, assinatura ou voz) |
| F3 | `TButton` | `widget/form/TButton.php` | 14 | 254 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TCheckButton` | `widget/form/TCheckButton.php` | 5 | 127 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TCheckGroup` | `widget/form/TCheckGroup.php` | 23 | 494 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TCheckList` | `widget/form/TCheckList.php` | 30 | 484 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TColor` | `widget/form/TColor.php` | 10 | 226 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TCombo` | `widget/form/TCombo.php` | 19 | 431 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TDate` | `widget/form/TDate.php` | 17 | 301 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TDateTime` | `widget/form/TDateTime.php` | 13 | 280 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TEntry` | `widget/form/TEntry.php` | 20 | 506 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste; voz depois) |
| F3 | `TField` | `widget/form/TField.php` | 35 | 481 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TFieldList` | `widget/form/TFieldList.php` | 37 | 905 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TFile` | `widget/form/TFile.php` | 21 | 403 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TForm` | `widget/form/TForm.php` | 30 | 548 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TFormSeparator` | `widget/form/TFormSeparator.php` | 4 | 78 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `THidden` | `widget/form/THidden.php` | 3 | 67 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `THtmlEditor` | `widget/form/THtmlEditor.php` | 16 | 258 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TIcon` | `widget/form/TIcon.php` | 1 | 37 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TImageCapture` | `widget/form/TImageCapture.php` | 1 | 26 | Python (nucleo.widget.form) + React (ui/form) | depois (câmera, assinatura ou voz) |
| F3 | `TImageCropper` | `widget/form/TImageCropper.php` | 21 | 460 | Python (nucleo.widget.form) + React (ui/form) | depois (câmera, assinatura ou voz) |
| F3 | `TLabel` | `widget/form/TLabel.php` | 11 | 225 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TLikertScale` | `widget/form/TLikertScale.php` | 14 | 299 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TModalForm` | `widget/form/TModalForm.php` | 26 | 404 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TMultiCombo` | `widget/form/TMultiCombo.php` | 6 | 108 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TMultiEntry` | `widget/form/TMultiEntry.php` | 10 | 237 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TMultiFile` | `widget/form/TMultiFile.php` | 18 | 350 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TMultiSearch` | `widget/form/TMultiSearch.php` | 16 | 316 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TNumeric` | `widget/form/TNumeric.php` | 2 | 32 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TPassword` | `widget/form/TPassword.php` | 8 | 212 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TQRCodeInputReader` | `widget/form/TQRCodeInputReader.php` | 4 | 116 | Python (nucleo.widget.form) + React (ui/form) | depois (câmera, assinatura ou voz) |
| F3 | `TRadioButton` | `widget/form/TRadioButton.php` | 2 | 60 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TRadioGroup` | `widget/form/TRadioGroup.php` | 22 | 489 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TSeekButton` | `widget/form/TSeekButton.php` | 14 | 298 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TSelect` | `widget/form/TSelect.php` | 20 | 411 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TSignaturePad` | `widget/form/TSignaturePad.php` | 10 | 281 | Python (nucleo.widget.form) + React (ui/form) | depois (câmera, assinatura ou voz) |
| F3 | `TSlider` | `widget/form/TSlider.php` | 5 | 108 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TSortList` | `widget/form/TSortList.php` | 18 | 364 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TSpinner` | `widget/form/TSpinner.php` | 10 | 224 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TText` | `widget/form/TText.php` | 11 | 241 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste; voz depois) |
| F3 | `TTime` | `widget/form/TTime.php` | 9 | 179 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TUniqueSearch` | `widget/form/TUniqueSearch.php` | 5 | 76 | Python (nucleo.widget.form) + React (ui/form) | pronto (com teste) |
| F3 | `TMenu` | `widget/menu/TMenu.php` | 5 | 168 | Python (nucleo.widget.menu) + React (ui/menu) | pronto (com teste) |
| F3 | `TMenuBar` | `widget/menu/TMenuBar.php` | 3 | 81 | Python (nucleo.widget.menu) + React (ui/menu) | pronto (com teste) |
| F3 | `TMenuItem` | `widget/menu/TMenuItem.php` | 17 | 287 | Python (nucleo.widget.menu) + React (ui/menu) | pronto (com teste) |
| F3 | `TMenuParser` | `widget/menu/TMenuParser.php` | 5 | 195 | Python (nucleo.widget.menu) + React (ui/menu) | pronto (com teste) |
| F3 | `AdiantiDatabaseWidgetTrait` | `widget/wrapper/AdiantiDatabaseWidgetTrait.php` | 2 | 163 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | pronto (com teste) |
| F3 | `TDBArrowStep` | `widget/wrapper/TDBArrowStep.php` | 3 | 72 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | pronto (com teste) |
| F3 | `TDBCheckGroup` | `widget/wrapper/TDBCheckGroup.php` | 2 | 64 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | pronto (com teste) |
| F3 | `TDBCheckList` | `widget/wrapper/TDBCheckList.php` | 2 | 87 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | pronto (com teste) |
| F3 | `TDBCombo` | `widget/wrapper/TDBCombo.php` | 2 | 65 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | pronto (com teste) |
| F3 | `TDBEntry` | `widget/wrapper/TDBEntry.php` | 6 | 137 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | pronto (com teste) |
| F3 | `TDBMultiCombo` | `widget/wrapper/TDBMultiCombo.php` | 7 | 127 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | pronto (com teste) |
| F3 | `TDBMultiSearch` | `widget/wrapper/TDBMultiSearch.php` | 11 | 407 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | pronto (com teste) |
| F3 | `TDBRadioGroup` | `widget/wrapper/TDBRadioGroup.php` | 2 | 64 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | pronto (com teste) |
| F3 | `TDBSeekButton` | `widget/wrapper/TDBSeekButton.php` | 6 | 141 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | pronto (com teste) |
| F3 | `TDBSelect` | `widget/wrapper/TDBSelect.php` | 2 | 65 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | pronto (com teste) |
| F3 | `TDBSortList` | `widget/wrapper/TDBSortList.php` | 1 | 43 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | pronto (com teste) |
| F3 | `TDBUniqueSearch` | `widget/wrapper/TDBUniqueSearch.php` | 5 | 129 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | pronto (com teste) |
| F3 | `TQuickForm` | `widget/wrapper/TQuickForm.php` | 20 | 425 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | pronto (com teste) |
| F3 | `TQuickGrid` | `widget/wrapper/TQuickGrid.php` | 2 | 74 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | pronto (com teste) |
| F3 | `TQuickNotebookForm` | `widget/wrapper/TQuickNotebookForm.php` | 6 | 111 | Python (nucleo.widget.wrapper) + React (ui/wrapper) | pronto (com teste) |
| F3 | `BootstrapDatagridWrapper` | `wrapper/BootstrapDatagridWrapper.php` | 6 | 94 | Python (nucleo.wrapper) + React (ui/wrapper) | pronto (com teste) |
| F3 | `BootstrapFormBuilder` | `wrapper/BootstrapFormBuilder.php` | 53 | 1110 | Python (nucleo.wrapper) + React (ui/wrapper) | pronto (com teste) |
| F3 | `BootstrapFormWrapper` | `wrapper/BootstrapFormWrapper.php` | 17 | 305 | Python (nucleo.wrapper) + React (ui/wrapper) | pronto (com teste) |
| F3 | `BootstrapNotebookWrapper` | `wrapper/BootstrapNotebookWrapper.php` | 6 | 149 | Python (nucleo.wrapper) + React (ui/wrapper) | pronto (com teste) |
| F4 | `AdiantiAutocompleteService` | `service/AdiantiAutocompleteService.php` | 1 | 112 | Python (nucleo.service) | pronto (com teste) |
| F4 | `AdiantiJob` | `service/AdiantiJob.php` | 0 | 14 | Python (nucleo.service) | pronto (com teste) |
| F4 | `AdiantiMultiSearchService` | `service/AdiantiMultiSearchService.php` | 1 | 172 | Python (nucleo.service) | pronto (com teste) |
| F4 | `AdiantiRecordService` | `service/AdiantiRecordService.php` | 7 | 248 | Python (nucleo.service) | pronto (com teste) |
| F4 | `AdiantiRestService` | `service/AdiantiRestService.php` | 0 | 14 | Python (nucleo.service) | pronto (com teste) |
| F4 | `AdiantiUploaderService` | `service/AdiantiUploaderService.php` | 3 | 165 | Python (nucleo.service) | pronto (com teste) |
| F4 | `TBarChart` | `widget/chart/TBarChart.php` | 6 | 107 | Python (nucleo.widget.chart) + React (ui/chart) | pronto (com teste) |
| F4 | `TChartBase` | `widget/chart/TChartBase.php` | 10 | 136 | Python (nucleo.widget.chart) + React (ui/chart) | pronto (com teste) |
| F4 | `TLineChart` | `widget/chart/TLineChart.php` | 4 | 87 | Python (nucleo.widget.chart) + React (ui/chart) | pronto (com teste) |
| F4 | `TNumericIndicator` | `widget/chart/TNumericIndicator.php` | 4 | 72 | Python (nucleo.widget.chart) + React (ui/chart) | pronto (com teste) |
| F4 | `TPieChart` | `widget/chart/TPieChart.php` | 3 | 72 | Python (nucleo.widget.chart) + React (ui/chart) | pronto (com teste) |
| F4 | `THtmlRenderer` | `widget/template/THtmlRenderer.php` | 10 | 401 | Python (nucleo.widget.template) + React (ui/template) | pronto (com teste) |
| F4 | `TActionLink` | `widget/util/TActionLink.php` | 7 | 123 | Python (nucleo.widget.util) + React (ui/util) | pronto (com teste) |
| F4 | `TBarcodeDisplay` | `widget/util/TBarcodeDisplay.php` | 6 | 102 | Python (nucleo.widget.util) + React (ui/util) | pronto (com teste) |
| F4 | `TBreadCrumb` | `widget/util/TBreadCrumb.php` | 4 | 94 | Python (nucleo.widget.util) + React (ui/util) | pronto (com teste) |
| F4 | `TCalendar` | `widget/util/TCalendar.php` | 10 | 219 | Python (nucleo.widget.util) + React (ui/util) | pronto (com teste) |
| F4 | `TCardView` | `widget/util/TCardView.php` | 34 | 688 | Python (nucleo.widget.util) + React (ui/util) | pronto (com teste) |
| F4 | `TDropDown` | `widget/util/TDropDown.php` | 13 | 312 | Python (nucleo.widget.util) + React (ui/util) | pronto (com teste) |
| F4 | `TExceptionView` | `widget/util/TExceptionView.php` | 0 | 95 | Python (nucleo.widget.util) + React (ui/util) | pronto (com teste) |
| F4 | `TFullCalendar` | `widget/util/TFullCalendar.php` | 25 | 358 | Python (nucleo.widget.util) + React (ui/util) | pronto (com teste) |
| F4 | `TGantt` | `widget/util/TGantt.php` | 35 | 1211 | Python (nucleo.widget.util) + React (ui/util) | pronto (com teste) |
| F4 | `THyperLink` | `widget/util/THyperLink.php` | 1 | 47 | Python (nucleo.widget.util) + React (ui/util) | pronto (com teste) |
| F4 | `TIconView` | `widget/util/TIconView.php` | 12 | 404 | Python (nucleo.widget.util) + React (ui/util) | pronto (com teste) |
| F4 | `TImage` | `widget/util/TImage.php` | 1 | 144 | Python (nucleo.widget.util) + React (ui/util) | pronto (com teste) |
| F4 | `TKanban` | `widget/util/TKanban.php` | 24 | 688 | Python (nucleo.widget.util) + React (ui/util) | pronto (com teste) |
| F4 | `TMiniLoader` | `widget/util/TMiniLoader.php` | 1 | 51 | Python (nucleo.widget.util) + React (ui/util) | pronto (com teste) |
| F4 | `TPageStep` | `widget/util/TPageStep.php` | 3 | 95 | Python (nucleo.widget.util) + React (ui/util) | pronto (com teste) |
| F4 | `TPillBar` | `widget/util/TPillBar.php` | 4 | 121 | Python (nucleo.widget.util) + React (ui/util) | pronto (com teste) |
| F4 | `TProgressBar` | `widget/util/TProgressBar.php` | 5 | 81 | Python (nucleo.widget.util) + React (ui/util) | pronto (com teste) |
| F4 | `TQRCodeDisplay` | `widget/util/TQRCodeDisplay.php` | 5 | 76 | Python (nucleo.widget.util) + React (ui/util) | pronto (com teste) |
| F4 | `TSourceCode` | `widget/util/TSourceCode.php` | 7 | 163 | Python (nucleo.widget.util) + React (ui/util) | pronto (com teste) |
| F4 | `TTextDisplay` | `widget/util/TTextDisplay.php` | 9 | 175 | Python (nucleo.widget.util) + React (ui/util) | pronto (com teste) |
| F4 | `TTimeline` | `widget/util/TTimeline.php` | 10 | 370 | Python (nucleo.widget.util) + React (ui/util) | pronto (com teste) |
| F4 | `TTreeView` | `widget/util/TTreeView.php` | 8 | 166 | Python (nucleo.widget.util) + React (ui/util) | pronto (com teste) |
| F4 | `TXMLBreadCrumb` | `widget/util/TXMLBreadCrumb.php` | 2 | 59 | Python (nucleo.widget.util) + React (ui/util) | pronto (com teste) |

Total: 195 classes.

## Equivalência de métodos (origem -> Núcleo)

Regra geral: `camelCase` vira `snake_case`, com os mesmos parâmetros e a mesma ordem. Só os métodos públicos aparecem aqui.

| Classe | Métodos |
|---|---|
| `AdiantiApplicationConfig` | `start` -> `start`, `validateExtensions` -> `validate_extensions`, `load` -> `load`, `apply` -> `apply`, `get` -> `get` |
| `AdiantiApplicationLoader` | `getLoadedClasses` -> `get_loaded_classes`, `isLoadedClass` -> `is_loaded_class`, `autoload` -> `autoload` |
| `AdiantiClassMap` | `getMap` -> `get_map`, `getAllowedClasses` -> `get_allowed_classes`, `getInternalClasses` -> `get_internal_classes`, `getAliases` -> `get_aliases` |
| `AdiantiCoreApplication` | `execute` -> `execute`, `filterInput` -> `filter_input`, `setRouter` -> `set_router`, `getRouter` -> `get_router`, `setActionVerification` -> `set_action_verification`, `getActionVerification` -> `get_action_verification`, `executeMethod` -> `execute_method`, `processRequest` -> `run` (o React monta a página), `gotoPage` -> `goto_page`, `loadPage` -> `load_page`, `postExec` -> `post_exec`, `loadPageSimple` -> `load_page_simple`, `loadPageURL` -> `load_page_url`, `postData` -> `post_data`, `buildHttpQuery` -> `build_http_query`, `reload` -> `reload`, `registerPage` -> não portado: o React cuida do histórico (`register_state` no `load_page`), `errorHandler` -> não portado: Python já lança exceção, `getHeaders` -> `get_headers`, `getRequestId` -> `get_request_id`, `getDebugMode` -> `get_debug_mode`, `getSystemURL` -> `get_system_url` |
| `AdiantiCoreLoader` | `loadClassMap` -> `load_class_map`, `setClassPath` -> `set_class_path`, `autoload` -> `autoload`, `legacyAutoload` -> `legacy_autoload`, `globalScope` -> não portado: `import` do Python |
| `AdiantiCoreTranslator` | `getInstance` -> não portado: estado por requisição em `contexto`, `setLanguage` -> `set_language`, `getLanguage` -> `get_language`, `translate` -> `translate` |
| `AdiantiHelpers` | `register` -> `register`, `a_dump` -> `a_dump` (função do módulo) |
| `AdiantiTemplateParser` | `parse` -> `parse` |
| `TConnection` | `open` -> `open`, `setConfigPath` -> `set_config_path`, `openArray` -> `open_array`, `getDatabaseInfo` -> `get_database_info`, `setDatabaseInfo` -> `set_database_info` |
| `TCriteria` | `__construct` -> `__init__`, `create` -> `create`, `__clone` -> `clone()`, `add` -> `add`, `mergeCriteria` -> `merge_criteria`, `isEmpty` -> `is_empty`, `getPreparedVars` -> `get_prepared_vars`, `dump` -> `dump`, `setProperty` -> `set_property`, `resetProperties` -> `reset_properties`, `setProperties` -> `set_properties`, `getProperty` -> `get_property`, `setCaseInsensitive` -> `set_case_insensitive`, `getCaseInsensitive` -> `get_case_insensitive` |
| `TDatabase` | `createDatabase` -> `create_database`, `dropTable` -> `drop_table`, `createTable` -> `create_table`, `dropColumn` -> `drop_column`, `addColumn` -> `add_column`, `insertData` -> `insert_data`, `updateData` -> `update_data`, `clearData` -> `clear_data`, `execute` -> `execute`, `batchExecute` -> `batch_execute`, `getData` -> `get_data`, `getRowData` -> `get_row_data`, `countData` -> `count_data`, `copyData` -> `copy_data`, `copyQuery` -> `copy_query`, `importFromFile` -> `import_from_file`, `exportToFile` -> `export_to_file` |
| `TExpression` | `dump` -> `dump` |
| `TFilter` | `__construct` -> `__init__`, `getPreparedVars` -> `get_prepared_vars`, `dump` -> `dump`, `setCaseInsensitive` -> `set_case_insensitive`, `getCaseInsensitive` -> `get_case_insensitive` |
| `TRecord` | `__construct` -> `__init__`, `getIterator` -> `__iter__`, `create` -> `create`, `__clone` -> `__copy__`, `__callStatic` -> `MetaRecord.__getattr__` (`Classe.find_in_transaction(banco, id)`, `Classe.where(...)`), `__get` -> `__getattr__`, `__set` -> `__setattr__`, `__isset` -> `__contains__`, `__unset` -> `__delattr__`, `getCacheControl` -> `get_cache_control`, `getEntity` -> `get_entity`, `getPrimaryKey` -> `get_primary_key`, `getPrimaryKeyValue` -> `get_primary_key_value`, `getCreatedAtColumn` -> `get_created_at_column`, `getUpdatedAtColumn` -> `get_updated_at_column`, `getDeletedAtColumn` -> `get_deleted_at_column`, `getPrefilters` -> `get_prefilters`, `hasSessionFilters` -> `has_session_filters`, `getCreatedByColumn` -> `get_created_by_column`, `getCreatedInColumn` -> `get_created_in_column`, `getUpdatedByColumn` -> `get_updated_by_column`, `getDeletedByColumn` -> `get_deleted_by_column`, `getUserByAttribute` -> `get_user_by_attribute`, `getByUserSessionIdentificator` -> `get_by_user_session_identificator`, `getByUnitSessionIdentificator` -> `get_by_unit_session_identificator`, `isCreatedBySessionUser` -> `is_created_by_session_user`, `mergeObject` -> `merge_object`, `fromArray` -> `from_array`, `toArray` -> `to_array`, `getVirtualData` -> `get_virtual_data`, `toJson` -> `to_json`, `render` -> `render`, `evaluate` -> `evaluate`, `addAttribute` -> `add_attribute`, `getAttributes` -> `get_attributes`, `getAttributeList` -> `get_attribute_list`, `store` -> `store`, `runReaders` -> `run_readers`, `exists` -> `exists`, `reload` -> `reload`, `load` -> `load`, `loadTrashed` -> `load_trashed`, `delete` -> `delete`, `restore` -> `restore`, `getFirstID` -> `get_first_id`, `getLastID` -> `get_last_id`, `getObjects` -> `get_objects`, `countObjects` -> `count_objects`, `checkDependencies` -> `check_dependencies`, `loadComposite` -> `load_composite`, `hasMany` -> `has_many`, `filterMany` -> `filter_many`, `findAggregationFor` -> `find_aggregation_for`, `findCompositionFor` -> `find_composition_for`, `findAssociationFor` -> `find_association_for`, `findDependencyFor` -> `find_dependency_for`, `deleteComposite` -> `delete_composite`, `saveComposite` -> `save_composite`, `loadAggregate` -> `load_aggregate`, `loadAggregatedClass` -> `load_aggregated_class`, `loadAggregateIds` -> `load_aggregate_ids`, `belongsToMany` -> `belongs_to_many`, `saveAggregate` -> `save_aggregate`, `first` -> `first`, `firstOrNew` -> `first_or_new`, `firstOrCreate` -> `first_or_create`, `last` -> `last`, `find` -> `find`, `initCache` -> não portado: interno do cache, `findCache` -> `find_cache`, `findCacheBy` -> `find_cache_by`, `preCache` -> `pre_cache`, `all` -> `all`, `save` -> `save`, `getIndexedArray` -> `get_indexed_array`, `select` -> `select`, `groupBy` -> `group_by`, `where` -> `where`, `set` -> `set`, `count` -> `count`, `orWhere` -> `or_where`, `orderBy` -> `order_by`, `take` -> `take`, `skip` -> `skip`, `withTrashed` -> `with_trashed` |
| `TRepository` | `__construct` -> `__init__`, `newObject` -> `new_object`, `getJoins` -> `get_joins`, `setCriteria` -> `set_criteria`, `getCriteria` -> `get_criteria`, `withTrashed` -> `with_trashed`, `join` -> `join`, `getEntity` -> `get_entity`, `select` -> `select`, `where` -> `where`, `addFilter` -> `add_filter`, `set` -> `set`, `orWhere` -> `or_where`, `orderBy` -> `order_by`, `groupBy` -> `group_by`, `take` -> `take`, `skip` -> `skip`, `load` -> `load`, `loadStatic` -> `load_static`, `getIndexedArray` -> `get_indexed_array`, `update` -> `update`, `delete` -> `delete`, `count` -> `count`, `countDistinctBy` -> `count_distinct_by`, `countBy` -> `count_by`, `countByAnd` -> `count_by_and`, `sumBy` -> `sum_by`, `sumByAnd` -> `sum_by_and`, `avgBy` -> `avg_by`, `avgByAnd` -> `avg_by_and`, `minBy` -> `min_by`, `minByAnd` -> `min_by_and`, `maxBy` -> `max_by`, `maxByAnd` -> `max_by_and`, `addAggregate` -> `add_aggregate`, `aggregate` -> `aggregate`, `get` -> `get`, `first` -> `first`, `last` -> `last`, `transform` -> `transform`, `transformColumn` -> `transform_column`, `filter` -> `filter`, `dump` -> `dump`, `getCollectionAttribute` -> `get_collection_attribute` |
| `TSqlDelete` | `getInstruction` -> `get_instruction` |
| `TSqlInsert` | `__construct` -> `__init__`, `setRowData` -> `set_row_data`, `unsetRowData` -> `unset_row_data`, `setCriteria` -> `set_criteria`, `getPreparedVars` -> `get_prepared_vars`, `getInstruction` -> `get_instruction` |
| `TSqlMultiInsert` | `__construct` -> `__init__`, `addRowValues` -> `add_row_values`, `setCriteria` -> `set_criteria`, `getInstruction` -> `get_instruction` |
| `TSqlSelect` | `addColumn` -> `add_column`, `getInstruction` -> `get_instruction`, `getStandardInstruction` -> interno de `get_instruction`, `getInterbaseInstruction` -> fora do escopo, `getSqlServerInstruction` -> fora do escopo, `getOracleInstruction` -> fora do escopo |
| `TSqlStatement` | `setEntity` -> `set_entity`, `getEntity` -> `get_entity`, `setCriteria` -> `set_criteria`, `getInstruction` -> `get_instruction` |
| `TSqlUpdate` | `setRowData` -> `set_row_data`, `unsetRowData` -> `unset_row_data`, `getPreparedVars` -> `get_prepared_vars`, `getInstruction` -> `get_instruction` |
| `TTransaction` | `open` -> `open`, `openFake` -> `open_fake`, `mute` -> `mute`, `get` -> `get`, `rollback` -> `rollback`, `close` -> `close`, `closeAll` -> `close_all`, `rollbackAll` -> `rollback_all`, `setLoggerFunction` -> `set_logger_function`, `setLogger` -> `set_logger`, `getLogger` -> `get_logger`, `log` -> `log`, `getDatabase` -> `get_database`, `getDatabaseInfo` -> `get_database_info`, `getEnclosingDelimiters` -> `get_enclosing_delimiters`, `getUniqId` -> `get_uniq_id`, `dump` -> `dump`, `adump` -> `adump` |
| `AdiantiHttpClient` | `request` -> `request` |
| `AdiantiLoggerInterface` | `write` -> `write` |
| `TLogger` | `__construct` -> `__init__`, `write` -> `write` |
| `TLoggerHTML` | `write` -> `write` |
| `TLoggerSTD` | `write` -> `write` |
| `TLoggerTPL` | `write` -> `write` |
| `TLoggerTXT` | `write` -> `write` |
| `TLoggerXML` | `write` -> `write` |
| `AdiantiRegistryInterface` | `enabled` -> `enabled`, `setValue` -> `set_value`, `getValue` -> `get_value`, `delValue` -> `del_value`, `clear` -> `clear` |
| `TAPCache` | `enabled` -> `enabled`, `setValue` -> `set_value`, `getValue` -> `get_value`, `delValue` -> `del_value`, `clear` -> `clear` |
| `TSession` | `__construct` -> `__init__`, `enabled` -> `enabled`, `withContext` -> `with_context`, `setValue` -> `set_value`, `getValue` -> `get_value`, `delValue` -> `del_value`, `regenerate` -> `regenerate`, `clear` -> `clear`, `freeSession` -> `free_session` |
| `AdiantiStringConversion` | `utf8Encode` -> `utf8_encode`, `utf8Decode` -> `utf8_decode`, `camelCaseFromUnderscore` -> `camel_case_from_underscore`, `underscoreFromCamelCase` -> `underscore_from_camel_case`, `removeAccent` -> `remove_accent`, `assureUnicode` -> `assure_unicode`, `assureISO` -> `assure_iso`, `slug` -> `slug`, `replaceBetween` -> `replace_between`, `getBetween` -> `get_between` |
| `AdiantiTemplateHandler` | `replace` -> `replace`, `evaluateExpression` -> `evaluate_expression`, `replaceFunctions` -> `replace_functions`, `processAttribution` -> `process_attribution` |
| `TCNPJValidator` | `validate` -> `validate` |
| `TCPFValidator` | `validate` -> `validate` |
| `TEmailValidator` | `validate` -> `validate` |
| `TFieldValidator` | `validate` -> `validate` |
| `TMaxLengthValidator` | `validate` -> `validate` |
| `TMaxValueValidator` | `validate` -> `validate` |
| `TMinLengthValidator` | `validate` -> `validate` |
| `TMinValueValidator` | `validate` -> `validate` |
| `TNumericValidator` | `validate` -> `validate` |
| `TRequiredListValidator` | `validate` -> `validate` |
| `TRequiredValidator` | `validate` -> `validate` |
| `TStrippedTextMaxLengthValidator` | `validate` -> `validate` |
| `TStrippedTextMinLengthValidator` | `validate` -> `validate` |
| `AdiantiFileSaveTrait` | `saveFile` -> `save_file`, `saveFiles` -> `save_files`, `saveFilesByComma` -> `save_files_by_comma`, `saveBinaryFile` -> `save_binary_file`, `saveBinaryFiles` -> `save_binary_files`, `loadBinaryFile` -> `load_binary_file`, `loadBinaryFiles` -> `load_binary_files` |
| `AdiantiMasterDetailTrait` | `storeItems` -> `store_items`, `loadItems` -> `load_items` |
| `AdiantiStandardCollectionTrait` | `onSearch` -> `on_search`, `onReload` -> `on_reload`, `show` -> `show` |
| `AdiantiStandardControlTrait` | só o construtor |
| `AdiantiStandardFormListTrait` | `setAfterSaveAction` -> `set_after_save_action`, `setUseMessages` -> `set_use_messages`, `setLimit` -> `set_limit`, `setDefaultOrder` -> `set_default_order`, `setCriteria` -> `set_criteria`, `setTransformer` -> `set_transformer`, `onReload` -> `on_reload`, `onSave` -> `on_save`, `onDelete` -> `on_delete`, `Delete` -> `delete`, `onClear` -> `on_clear`, `onEdit` -> `on_edit`, `show` -> `show` |
| `AdiantiStandardFormTrait` | `setAfterSaveAction` -> `set_after_save_action`, `setAfterSaveCallback` -> `set_after_save_callback`, `setUseMessages` -> `set_use_messages`, `setUseToast` -> `set_use_toast`, `onSave` -> `on_save`, `onClear` -> `on_clear`, `onEdit` -> `on_edit` |
| `AdiantiStandardListExportTrait` | `onExportCSV` -> `on_export_csv`, `onExportXLS` -> `on_export_xls`, `onExportXML` -> `on_export_xml`, `onExportPDF` -> `on_export_pdf` |
| `AdiantiStandardListTrait` | `enableTotalRow` -> `enable_total_row`, `onInlineEdit` -> `on_inline_edit`, `onDelete` -> `on_delete`, `Delete` -> `delete`, `onDeleteCollection` -> `on_delete_collection`, `deleteCollection` -> `delete_collection` |
| `TStandardForm` | só o construtor |
| `TStandardFormList` | só o construtor |
| `TStandardList` | só o construtor |
| `TStandardSeek` | `render` -> `render`, `fill` -> `fill`, `onSearch` -> `on_search`, `onReload` -> `on_reload`, `onSetup` -> `on_setup`, `onSelect` -> `on_select`, `show` -> `show` |
| `AdiantiController` | interface, sem métodos |
| `AdiantiPageControlTrait` | `run` -> `run`, `setPageName` -> `set_page_name`, `setPageType` -> `set_page_type`, `getClassName` -> `get_class_name`, `setIsWrapped` -> `set_is_wrapped`, `callIfExists` -> `call_if_exists` |
| `TAction` | `disableState` -> `disable_state`, `cloneWithParameters` -> `clone_with_parameters`, `getFieldParameters` -> `get_field_parameters`, `toString` -> `to_string`, `setParameter` -> `set_parameter`, `setParameters` -> `set_parameters`, `getParameter` -> `get_parameter`, `getParameters` -> `get_parameters`, `getAction` -> `get_action`, `setProperty` -> `set_property`, `getProperty` -> `get_property`, `prepare` -> `prepare`, `preserveRequestParameters` -> `preserve_request_parameters`, `serialize` -> `serialize`, `validate` -> `validate`, `isStatic` -> `is_static`, `usePopover` -> `use_popover`, `isPopover` -> `is_popover` |
| `TPage` | `create` -> `create`, `setPageTitle` -> `set_page_title`, `setTargetContainer` -> `set_target_container`, `getTargetContainer` -> `get_target_container`, `include_js` -> não portado: o React carrega os próprios arquivos, `include_css` -> não portado: o React carrega os próprios arquivos, `register_css` -> não portado: o React carrega os próprios arquivos, `openFile` -> `open_file`, `openPage` -> `open_page`, `getLoadedCSS` -> não portado: o React carrega os próprios arquivos, `getLoadedJS` -> não portado: o React carrega os próprios arquivos, `isMobile` -> `is_mobile`, `setCurtainWidth` -> `set_curtain_width`, `show` -> `show` |
| `TWindow` | `setTargetContainer` -> `set_target_container`, `enableMobileFullScreen` -> `enable_mobile_full_screen`, `getId` -> `get_id`, `create` -> `create`, `removePadding` -> `remove_padding`, `removeTitleBar` -> `remove_title_bar`, `setDialogClass` -> `set_dialog_class`, `setStackOrder` -> `set_stack_order`, `setTitle` -> `set_title`, `setModal` -> `set_modal`, `disableEscape` -> `disable_escape`, `disableScrolling` -> `disable_scrolling`, `enableScrolling` -> `enable_scrolling`, `setSize` -> `set_size`, `setWidth` -> `set_width`, `setHeight` -> `set_height`, `setMinWidth` -> `set_min_width`, `setMaxWidth` -> `set_max_width`, `setMaxHeight` -> `set_max_height`, `setPosition` -> `set_position`, `setProperty` -> `set_property`, `add` -> `add`, `setCloseAction` -> `set_close_action`, `blockUI` -> `block_ui`, `unBlockUI` -> `un_block_ui`, `closeWindow` -> `close_window`, `closeAll` -> `close_all`, `closeWindowByName` -> `close_window_by_name`, `show` -> `show` |
| `TElement` | `enableVoidElement` -> não há HTML no servidor, `tag` -> `tag`, `hide` -> `hide`, `before` -> `before`, `after` -> `after`, `getBeforeElement` -> `get_before_element`, `getAfterElement` -> `get_after_element`, `setName` -> `set_name`, `getName` -> `get_name`, `setIsWrapped` -> `set_is_wrapped`, `getIsWrapped` -> `get_is_wrapped`, `setProperty` -> `set_property`, `setProperties` -> `set_properties`, `getProperty` -> `get_property`, `getProperties` -> `get_properties`, `add` -> `add`, `addMany` -> `add_many`, `insert` -> `insert`, `setUseLineBreaks` -> não há HTML no servidor, `setUseSingleQuotes` -> não há HTML no servidor, `del` -> `delete_child`, `getChildren` -> `get_children`, `find` -> `find`, `get` -> `get`, `openTag` -> não há HTML no servidor, `open` -> não há HTML no servidor, `show` -> `show`, `closeTag` -> não há HTML no servidor, `close` -> não há HTML no servidor, `getContents` -> `get_contents`, `clearChildren` -> `clear_children` |
| `TScript` | `create` -> `create`, `importFromFile` -> o React carrega os próprios arquivos |
| `TStyle` | `importFromFile` -> o React carrega os próprios arquivos, `getName` -> `get_name`, `findStyle` -> não há HTML no servidor, `hasContent` -> `has_content`, `getContent` -> `get_content`, `getInline` -> `get_inline`, `getContents` -> `get_contents`, `show` -> não há HTML no servidor |
| `TExpander` | `setCaretSide` -> `set_caret_side`, `setPullSide` -> `set_pull_side`, `setButtonProperty` -> `set_button_property`, `setProperty` -> `set_property`, `add` -> `add`, `show` -> `show` |
| `TFrame` | `getSize` -> `get_size`, `setLegend` -> `set_legend`, `getLegend` -> `get_legend`, `getId` -> `get_id` |
| `THBox` | `add` -> `add`, `addRowSet` -> `add_row_set`, `pack` -> `pack` |
| `TJQueryDialog` | `disableEscape` -> `disable_escape`, `disableScrolling` -> `disable_scrolling`, `enableScrolling` -> `enable_scrolling`, `enableMobileFullScreen` -> `enable_mobile_full_screen`, `setDialogClass` -> `set_dialog_class`, `setCloseAction` -> `set_close_action`, `setUseOKButton` -> `set_use_ok_button`, `setTitle` -> `set_title`, `setModal` -> `set_modal`, `setResizable` -> o React decide a aparência, `setDraggable` -> o React decide a aparência, `getId` -> `get_id`, `setSize` -> `set_size`, `setWidth` -> `set_width`, `setHeight` -> `set_height`, `setMinWidth` -> `set_min_width`, `setMaxWidth` -> `set_max_width`, `setMaxHeight` -> `set_max_height`, `setPosition` -> `set_position`, `addAction` -> `add_action`, `setStackOrder` -> `set_stack_order`, `show` -> `show`, `close` -> `close`, `closeById` -> `close_by_id`, `closeAll` -> `close_all`, `closeLatest` -> `close_latest` |
| `TNotebook` | `setTabsVisibility` -> `set_tabs_visibility`, `setTabsSensibility` -> `set_tabs_sensibility`, `getId` -> `get_id`, `setSize` -> `set_size`, `getSize` -> `get_size`, `setCurrentPage` -> `set_current_page`, `getCurrentPage` -> `get_current_page`, `appendPage` -> `append_page`, `getPageCount` -> `get_page_count`, `setTabAction` -> `set_tab_action`, `render` -> `show`, `show` -> `show` |
| `TPageFrame` | `setId` -> `set_id`, `setClass` -> `set_class`, `setMethod` -> `set_method`, `setSize` -> `set_size`, `setParameter` -> `set_parameter`, `preserveRequestParameters` -> `preserve_request_parameters`, `show` -> `show` |
| `TPageWrapper` | `setId` -> `set_id`, `setClass` -> `set_class`, `setMethod` -> `set_method`, `setSize` -> `set_size`, `setParameter` -> `set_parameter`, `preserveRequestParameters` -> `preserve_request_parameters`, `show` -> `show` |
| `TPanel` | `setSize` -> `set_size`, `getSize` -> `get_size`, `put` -> `put`, `show` -> `show` |
| `TPanelGroup` | `pack` -> `pack`, `collapse` -> `collapse`, `setTitle` -> `set_title`, `addHeaderActionLink` -> `add_header_action_link`, `addHeaderWidget` -> `add_header_widget`, `add` -> `add`, `getHeader` -> `get_header`, `getBody` -> `get_body`, `getFooter` -> `get_footer`, `addFooter` -> `add_footer` |
| `TScroll` | `setSize` -> `set_size`, `setMargin` -> `set_margin`, `setTransparency` -> `set_transparency`, `show` -> `show` |
| `TTable` | `create` -> `create`, `addSection` -> `add_section`, `addRow` -> `add_row`, `addRowSet` -> `add_row_set`, `fromData` -> `from_data` |
| `TTableCell` | só o construtor |
| `TTableRow` | `addCell` -> `add_cell`, `addMultiCell` -> `add_multi_cell`, `clearChildren` -> `clear_children` |
| `TVBox` | `add` -> `add`, `addColSet` -> `add_col_set`, `pack` -> `pack` |
| `TDataGrid` | `setId` -> `set_id`, `setMutationAction` -> não portado: use `change_action` nos campos, `setActionSide` -> `set_action_side`, `generateHiddenFields` -> não precisa: a ação leva os parâmetros, `disableHtmlConversion` -> não precisa: texto nunca é HTML, `getOutputData` -> `get_output_data`, `enablePopover` -> `enable_popover`, `makeScrollable` -> `make_scrollable`, `isScrollable` -> `is_scrollable`, `setActionWidth` -> o React decide a aparência, `disableDefaultClick` -> não precisa: clicar na linha não executa ação, `setHeight` -> `set_height`, `getHeight` -> `get_height`, `addColumn` -> `add_column`, `getColumns` -> `get_columns`, `addAction` -> `add_action`, `setActions` -> `set_actions`, `prepareForPrinting` -> `prepare_for_printing`, `isPrinting` -> `is_printing`, `setPageSize` -> `set_page_size`, `getPageSize` -> `get_page_size`, `setPageOrientation` -> `set_page_orientation`, `getPageOrientation` -> `get_page_orientation`, `addActionGroup` -> `add_action_group`, `getTotalColumns` -> `get_total_columns`, `addGroup` -> `add_group`, `getGroups` -> `get_groups`, `setGroupColumn` -> `set_group_column`, `useGroupTotal` -> `use_group_total`, `remapGroupColumn` -> `remap_group_column`, `clear` -> `clear`, `createModel` -> `create_model`, `getHead` -> não há HTML no servidor, `getBody` -> não há HTML no servidor, `prependRow` -> não portado: `append_row` ou recarregar a lista, `insert` -> `insert`, `addItems` -> `add_items`, `addItem` -> `add_item`, `getColumnContent` -> `get_column_content`, `appendRow` -> `append_row`, `removeRowById` -> `remove_row_by_id`, `replaceRowById` -> `replace_row_by_id`, `getItems` -> `get_items`, `rebuild` -> `rebuild`, `getRowIndex` -> `get_row_index`, `getRow` -> `get_row`, `getWidth` -> `get_width`, `setPageNavigation` -> `set_page_navigation`, `getPageNavigation` -> `get_page_navigation`, `setSearchForm` -> `set_search_form`, `setEditForm` -> `set_edit_form`, `getSearchForm` -> `get_search_form`, `getEditForm` -> `get_edit_form`, `setMetadata` -> `set_metadata`, `getMetadata` -> `get_metadata`, `setSearchAttributes` -> `set_search_attributes`, `enableSearch` -> `enable_search`, `show` -> `show` |
| `TDataGridAction` | `enablePost` -> `enable_post`, `setField` -> `set_field`, `setFields` -> `set_fields`, `getField` -> `get_field`, `getFields` -> `get_fields`, `fieldDefined` -> `field_defined`, `setImage` -> `set_image`, `getImage` -> `get_image`, `setLabel` -> `set_label`, `setTitle` -> `set_title`, `getLabel` -> `get_label`, `getTitle` -> `get_title`, `setButtonClass` -> `set_button_class`, `getButtonClass` -> `get_button_class`, `setUseButton` -> `set_use_button`, `getUseButton` -> `get_use_button`, `setDisplayCondition` -> `set_display_condition`, `getDisplayCondition` -> `get_display_condition`, `prepare` -> `prepare`, `serialize` -> `serialize` |
| `TDataGridActionGroup` | `getLabel` -> `get_label`, `getIcon` -> `get_icon`, `addAction` -> `add_action`, `addSeparator` -> `add_separator`, `addHeader` -> `add_header`, `getActions` -> `get_actions`, `getHeaders` -> `get_headers`, `getSeparators` -> `get_separators` |
| `TDataGridColumn` | `setVisibility` -> `set_visibility`, `enableAutoHide` -> `enable_auto_hide`, `disablePrinting` -> `disable_printing`, `enableSearch` -> `enable_search`, `enableHtmlConversion` -> não precisa: texto nunca é HTML, `disableHtmlConversion` -> não precisa: texto nunca é HTML, `hasHtmlConversionEnabled` -> não precisa: texto nunca é HTML, `getInputSearch` -> o React desenha o campo, `isSearchable` -> `is_searchable`, `isPrintable` -> `is_printable`, `isVisible` -> `is_visible`, `setProperty` -> não há HTML no servidor, `setDataProperty` -> não há HTML no servidor, `getProperty` -> não há HTML no servidor, `getDataProperty` -> não há HTML no servidor, `getProperties` -> não há HTML no servidor, `getDataProperties` -> não há HTML no servidor, `setName` -> `set_name`, `getName` -> `get_name`, `getLabel` -> `get_label`, `setLabel` -> `set_label`, `getAlign` -> `get_align`, `getWidth` -> `get_width`, `setAction` -> `set_action`, `getAction` -> `get_action`, `removeAction` -> `remove_action`, `setEditAction` -> `set_edit_action`, `getEditAction` -> `get_edit_action`, `setTransformer` -> `set_transformer`, `getTransformer` -> `get_transformer`, `enableTotal` -> `enable_total`, `setTotalFunction` -> `set_total_function`, `getTotalCallback` -> `get_total_callback`, `getTotalFunction` -> `get_total_function`, `getTotalMask` -> `get_total_mask`, `getTotalFunctionLabel` -> `get_total_function_label`, `totalTransformed` -> `total_transformed` |
| `TPageNavigation` | `hide` -> `hide`, `enableCounters` -> `enable_counters`, `setLimit` -> `set_limit`, `getLimit` -> `get_limit`, `setWidth` -> o React decide a aparência, `setCount` -> `set_count`, `getCount` -> `get_count`, `setPage` -> `set_page`, `getPage` -> `get_page`, `setFirstPage` -> não precisa: o React mostra todas as páginas próximas, `setOrder` -> `set_order`, `setDirection` -> `set_direction`, `setProperties` -> `set_properties`, `setAction` -> `set_action`, `show` -> `show` |
| `TAlert` | só o construtor |
| `TInputDialog` | só o construtor |
| `TMessage` | só o construtor |
| `TQuestion` | só o construtor |
| `TToast` | `show` -> `show` |
| `AdiantiFormInterface` | `setName` -> `set_name`, `getName` -> `get_name`, `addField` -> `add_field`, `delField` -> `del_field`, `setFields` -> `set_fields`, `getField` -> `get_field`, `getFields` -> `get_fields`, `clear` -> `clear`, `setData` -> `set_data`, `getData` -> `get_data`, `validate` -> `validate`, `show` -> `show` |
| `AdiantiWidgetInterface` | `setName` -> `set_name`, `getName` -> `get_name`, `setValue` -> `set_value`, `getValue` -> `get_value`, `show` -> `show` |
| `TArrowStep` | `disableField` -> `disable_field`, `enableField` -> `enable_field`, `clearField` -> `clear_field`, `defineCurrent` -> `define_current`, `setEditable` -> `set_editable`, `getEditable` -> `get_editable`, `getPostData` -> `get_post_data`, `setFormName` -> `set_form_name`, `setName` -> `set_name`, `getName` -> `get_name`, `setValue` -> `set_value`, `getValue` -> `get_value`, `setHideText` -> `set_hide_text`, `setFontSize` -> o React decide a aparência, `setFilledColor` -> `set_filled_color`, `setFilledFontColor` -> `set_filled_font_color`, `setUnfilledColor` -> `set_unfilled_color`, `setUnfilledFontColor` -> `set_unfilled_font_color`, `setWidth` -> `set_width`, `getWidth` -> `get_width`, `setSize` -> `set_size`, `setHeight` -> `set_height`, `getHeight` -> `get_height`, `getSize` -> `get_size`, `addItem` -> `add_item`, `setColorItems` -> `set_color_items`, `setItems` -> `set_items`, `addItems` -> `add_items`, `getItems` -> `get_items`, `getItem` -> `get_item`, `setAction` -> `set_action`, `getAction` -> `get_action`, `setCurrentKey` -> `set_current_key`, `getCurrent` -> `get_current`, `setCurrent` -> `set_current`, `show` -> `show` |
| `TButton` | `create` -> `create`, `addStyleClass` -> `add_style_class`, `setAction` -> `set_action`, `getAction` -> `get_action`, `setTagName` -> não há HTML no servidor, `setImage` -> `set_image`, `setLabel` -> `set_label`, `getLabel` -> `get_label`, `addFunction` -> `add_function`, `setProperty` -> `set_property`, `getProperty` -> `get_property`, `enableField` -> `enable_field`, `disableField` -> `disable_field`, `show` -> `show`; `set_default` é novo (Enter aciona) |
| `TCheckButton` | `setUseSwitch` -> `set_use_switch`, `setIndexValue` -> `set_index_value`, `after` -> `after`, `show` -> `show` |
| `TCheckGroup` | `checkAll` -> `check_all`, `setLayout` -> `set_layout`, `getLayout` -> `get_layout`, `setBreakItems` -> `set_break_items`, `setUseButton` -> `set_use_button`, `setUseSwitch` -> `set_use_switch`, `addItems` -> `add_items`, `reverse` -> `reverse`, `getItems` -> `get_items`, `getButtons` -> não há HTML no servidor, `getLabels` -> não há HTML no servidor, `setValueSeparator` -> `set_value_separator`, `setValue` -> `set_value`, `getPostData` -> `get_post_data`, `setChangeAction` -> `set_change_action`, `setChangeFunction` -> `set_change_function`, `reload` -> `reload`, `enableField` -> `enable_field`, `disableField` -> `disable_field`, `clearField` -> `clear_field`, `show` -> `show` |
| `TCheckList` | `setSelectAction` -> `set_select_action`, `disableHtmlConversion` -> não precisa: texto nunca é HTML, `setSize` -> `set_size`, `getSize` -> `get_size`, `setId` -> `set_id`, `checkAll` -> `check_all`, `checkNone` -> `check_none`, `disableCheckAll` -> `disable_check_all`, `setName` -> `set_name`, `getName` -> `get_name`, `setValue` -> `set_value`, `getValue` -> `get_value`, `setIdColumn` -> `set_id_column`, `addColumn` -> `add_column`, `addItem` -> `add_item`, `addItems` -> `add_items`, `fillWith` -> `fill_with`, `clear` -> `clear`, `getFields` -> não precisa: a lista é um campo só, `setFormName` -> `set_form_name`, `getFormName` -> `get_form_name`, `setValueSeparator` -> `set_value_separator`, `getPostData` -> `get_post_data`, `addValidation` -> `add_validation`, `getValidations` -> `get_validations`, `validate` -> `validate`, `enableField` -> `enable_field`, `disableField` -> `disable_field`, `show` -> `show` |
| `TColor` | `setOption` -> o React decide a aparência, `getOptions` -> o React decide a aparência, `getOption` -> o React decide a aparência, `setTheme` -> o React decide a aparência, `enableField` -> `enable_field`, `disableField` -> `disable_field`, `setChangeFunction` -> `set_change_function`, `setChangeAction` -> `set_change_action`, `show` -> `show` |
| `TCombo` | `setBooleanMode` -> `set_boolean_mode`, `setValue` -> `set_value`, `getValue` -> `get_value`, `clear` -> `clear`, `addItems` -> `add_items`, `reverse` -> `reverse`, `getItems` -> `get_items`, `enableSearch` -> `enable_search`, `getPostData` -> `get_post_data`, `setChangeAction` -> `set_change_action`, `setChangeFunction` -> `set_change_function`, `reload` -> `reload`, `enableField` -> `enable_field`, `disableField` -> `disable_field`, `clearField` -> `clear_field`, `setDefaultOption` -> `set_default_option`, `renderItems` -> não há HTML no servidor, `show` -> `show` |
| `TDate` | `setValue` -> `set_value`, `getPostData` -> `get_post_data`, `convertToMask` -> `convert_to_mask`, `setMask` -> `set_mask`, `getMask` -> `get_mask`, `setDatabaseMask` -> `set_database_mask`, `getDatabaseMask` -> `get_database_mask`, `setOption` -> o React decide a aparência, `setExitAction` -> `set_exit_action`, `setChangeAction` -> `set_change_action`, `setChangeFunction` -> `set_change_function`, `date2us` -> `date2us`, `date2br` -> `date2br`, `enableField` -> `enable_field`, `disableField` -> `disable_field`, `show` -> `show` |
| `TDateTime` | `setValue` -> `set_value`, `getPostData` -> `get_post_data`, `convertToMask` -> `convert_to_mask`, `setChangeFunction` -> `set_change_function`, `setExitAction` -> `set_exit_action`, `setChangeAction` -> `set_change_action`, `setMask` -> `set_mask`, `setDatabaseMask` -> `set_database_mask`, `setOption` -> o React decide a aparência, `enableField` -> `enable_field`, `disableField` -> `disable_field`, `show` -> `show` |
| `TEntry` | `enableToggleVisibility` -> `enable_toggle_visibility`, `setInputType` -> `set_input_type`, `setInnerIcon` -> `set_inner_icon`, `exitOnEnter` -> `exit_on_enter`, `setMask` -> `set_mask`, `setNumericMask` -> `set_numeric_mask`, `setValue` -> `set_value`, `getPostData` -> `get_post_data`, `setMaxLength` -> `set_max_length`, `setCompletion` -> `set_completion`, `setExitAction` -> `set_exit_action`, `setExitFunction` -> `set_exit_function`, `disableAutoComplete` -> `disable_auto_complete`, `forceLowerCase` -> `force_lower_case`, `forceUpperCase` -> `force_upper_case`, `setDelimiter` -> `set_delimiter`, `setMinLength` -> `set_min_length`, `reloadCompletion` -> `reload_completion`, `changeMask` -> `change_mask`, `enableSpeechRecognition` -> depois (voz), `show` -> `show` |
| `TField` | `setTagName` -> não há HTML no servidor, `setValueCallback` -> `set_value_callback`, `setLabel` -> `set_label`, `getLabel` -> `get_label`, `setName` -> `set_name`, `getName` -> `get_name`, `setId` -> `set_id`, `getId` -> `get_id`, `setValue` -> `set_value`, `getValue` -> `get_value`, `setFormName` -> `set_form_name`, `getFormName` -> `get_form_name`, `setTip` -> `set_tip`, `getPostData` -> `get_post_data`, `setEditable` -> `set_editable`, `getEditable` -> `get_editable`, `setProperty` -> `set_property`, `getPropertiesAsString` -> não há HTML no servidor, `getProperty` -> `get_property`, `setSize` -> `set_size`, `getSize` -> `get_size`, `addValidation` -> `add_validation`, `getValidations` -> `get_validations`, `isRequired` -> `is_required`, `validate` -> `validate`, `getContents` -> `get_contents`, `enableField` -> `enable_field`, `disableField` -> `disable_field`, `clearField` -> `clear_field` |
| `TFieldList` | `disablePostEmptyRow` -> `disable_post_empty_row`, `getPostData` -> `get_post_data`, `getRowCount` -> `get_row_count`, `disableRemoveButton` -> `disable_remove_button`, `enableSorting` -> `enable_sorting`, `generateAria` -> não precisa: o React liga rótulo e campo sozinho, `setSortAction` -> `set_sort_action`, `setRemoveFunction` -> `set_remove_action`, `setRemoveAction` -> `set_remove_action`, `setCloneFunction` -> `set_clone_action`, `addButtonFunction` -> `add_button_function`, `addButtonAction` -> `add_button_action`, `setTotalUpdateAction` -> `set_total_update_action`, `setFieldPrefix` -> `set_field_prefix`, `getFieldPrefix` -> `get_field_prefix`, `addField` -> `add_field`, `addHeader` -> `add_header`, `enableEmptyRows` -> `enable_empty_rows`, `enableCloneButton` -> `enable_clone_button`, `addDetail` -> `add_detail`, `setCloneAction` -> `set_clone_action`, `addCloneAction` -> `add_clone_action`, `addTotalFields` -> `sum` nas propriedades de `add_field`, `clear` -> `clear_rows`, `clearRows` -> `clear_rows`, `addRows` -> `add_rows`, `makeScrollable` -> `make_scrollable`, `getHead` -> não há HTML no servidor, `getFoot` -> não há HTML no servidor, `getBody` -> não há HTML no servidor, `enableField` -> `enable_field`, `disableField` -> `disable_field`, `setMetadata` -> `set_metadata`, `getMetadata` -> `get_metadata`, `sendData` -> `send_data`, `show` -> `show` |
| `TFile` | `enableImageGallery` -> `enable_image_gallery`, `enablePopover` -> `enable_popover`, `setLimitUploadSize` -> `set_limit_upload_size`, `enablePHPFileUploadLimit` -> o limite é o de `application.toml`, `setDisplayMode` -> o React decide a aparência, `setService` -> `set_service`, `setAllowedExtensions` -> `set_allowed_extensions`, `enableFileHandling` -> não precisa: o valor já é `{file_id, file_name}`, `disableFileHandling` -> não precisa: o valor já é `{file_id, file_name}`, `setPlaceHolder` -> o React decide a aparência, `setSize` -> `set_size`, `setHeight` -> o React decide a aparência, `getPostData` -> `get_post_data`, `setValue` -> `set_value`, `show` -> `show`, `setCompleteAction` -> `set_complete_action`, `setErrorAction` -> `set_error_action`, `enableField` -> `enable_field`, `disableField` -> `disable_field`, `clearField` -> `clear_field` |
| `TForm` | `setTagName` -> não há HTML no servidor, `silentField` -> `silent_field`, `setProperty` -> `set_property`, `setVirtualProperty` -> `set_virtual_property`, `getVirtualProperty` -> `get_virtual_property`, `unsetProperty` -> não há HTML no servidor, `getFormByName` -> `get_form_by_name`, `setName` -> `set_name`, `getName` -> `get_name`, `sendData` -> `send_data`, `setEditable` -> `set_editable`, `addField` -> `add_field`, `delField` -> `del_field`, `delFields` -> `del_fields`, `setFields` -> `set_fields`, `getField` -> `get_field`, `getFields` -> `get_fields`, `clear` -> `clear`, `setData` -> `set_data`, `getData` -> `get_data`, `getValues` -> `get_values`, `validate` -> `validate`, `add` -> `add`, `pack` -> `pack`, `getChild` -> `get_child`, `enableField` -> `enable_field`, `disableField` -> `disable_field`, `show` -> `show` |
| `TFormSeparator` | `setFontSize` -> `set_font_size`, `setFontColor` -> `set_font_color`, `setSeparatorColor` -> `set_separator_color` |
| `THidden` | `getPostData` -> `get_post_data`, `show` -> `show` |
| `THtmlEditor` | `setMaxLength` -> `set_max_length`, `setOption` -> o React decide a aparência, `addCustomButton` -> o React decide a aparência, `setSize` -> `set_size`, `getSize` -> `get_size`, `disableToolbar` -> `disable_toolbar`, `setCompletion` -> não portado, `disableXssProtection` -> não existe: o HTML é sempre limpo, `enableField` -> `enable_field`, `disableField` -> `disable_field`, `clearField` -> `clear_field`, `reloadCompletion` -> não portado, `insertText` -> `insert_text`, `insertHTML` -> `insert_html`, `show` -> `show` |
| `TIcon` | só o construtor |
| `TLabel` | `enableToggleVisibility` -> `enable_toggle_visibility`, `setFontSize` -> `set_font_size`, `setFontStyle` -> `set_font_style`, `setFontFace` -> o React decide a aparência, `setFontColor` -> `set_font_color`, `setTextAlign` -> `set_text_align`, `setStyleProperty` -> o React decide a aparência, `add` -> `add`, `getValue` -> `get_value`, `show` -> `show` |
| `TLikertScale` | `enableFullWidth` -> `enable_full_width`, `addItems` -> `add_items`, `getItems` -> `get_items`, `getButtons` -> não há HTML no servidor, `getLabels` -> não há HTML no servidor, `setChangeAction` -> `set_change_action`, `setChangeFunction` -> `set_change_function`, `reload` -> `reload`, `enableField` -> `enable_field`, `disableField` -> `disable_field`, `clearField` -> `clear_field`, `show` -> `show` |
| `TModalForm` | `getId` -> `get_id`, `setFormTitle` -> `set_form_title`, `getFormTitle` -> `get_form_title`, `setName` -> `set_name`, `getName` -> `get_name`, `addField` -> `add_field`, `delField` -> `del_field`, `setFields` -> `set_fields`, `getField` -> `get_field`, `getFields` -> `get_fields`, `clear` -> `clear`, `setData` -> `set_data`, `getData` -> `get_data`, `getActions` -> `get_actions`, `validate` -> `validate`, `addRowField` -> `add_row_field`, `addRowContent` -> `add_row_content`, `addAction` -> `add_action`, `addFooterAction` -> `add_footer_action`, `addFooterActionLink` -> `add_footer_action_link`, `setModalClass` -> o React decide a aparência, `render` -> `show`, `show` -> `show` |
| `TMultiCombo` | `enableField` -> `enable_field`, `disableField` -> `disable_field`, `clearField` -> `clear_field`, `reload` -> `reload`, `show` -> `show` |
| `TMultiEntry` | `setSize` -> `set_size`, `setMaxSize` -> `set_max_size`, `enableField` -> `enable_field`, `disableField` -> `disable_field`, `clearField` -> `clear_field`, `setValueSeparator` -> `set_value_separator`, `setValue` -> `set_value`, `getPostData` -> `get_post_data`, `show` -> `show` |
| `TMultiFile` | `enableImageGallery` -> `enable_image_gallery`, `enableImageCapture` -> depois (câmera), `enablePopover` -> `enable_popover`, `setService` -> `set_service`, `setAllowedExtensions` -> `set_allowed_extensions`, `enableFileHandling` -> não precisa: o valor já é `{file_id, file_name}`, `disableFileHandling` -> não precisa: o valor já é `{file_id, file_name}`, `setSize` -> `set_size`, `setHeight` -> o React decide a aparência, `getPostData` -> `get_post_data`, `setLimitUploadSize` -> `set_limit_upload_size`, `enablePHPFileUploadLimit` -> o limite é o de `application.toml`, `setValue` -> `set_value`, `show` -> `show`, `setCompleteAction` -> `set_complete_action`, `enableField` -> `enable_field`, `disableField` -> `disable_field`, `clearField` -> `clear_field` |
| `TMultiSearch` | `disableMultiple` -> `disable_multiple`, `disableClear` -> `disable_clear`, `disableSearch` -> `disable_search`, `setSize` -> `set_size`, `getSize` -> `get_size`, `setMinLength` -> `set_min_length`, `setMaxSize` -> `set_max_size`, `setValueSeparator` -> `set_value_separator`, `setValue` -> `set_value`, `getPostData` -> `get_post_data`, `enableField` -> `enable_field`, `disableField` -> `disable_field`, `clearField` -> `clear_field`, `setOption` -> o React decide a aparência, `show` -> `show` |
| `TNumeric` | `setAllowNegative` -> `set_allow_negative` |
| `TPassword` | `enableToggleVisibility` -> `enable_toggle_visibility`, `disableToggleVisibility` -> `disable_toggle_visibility`, `setExitAction` -> `set_exit_action`, `setMaxLength` -> `set_max_length`, `setInnerIcon` -> `set_inner_icon`, `setExitFunction` -> `set_exit_function`, `disableAutoComplete` -> `disable_auto_complete`, `show` -> `show` |
| `TRadioButton` | `show` -> `show` |
| `TRadioGroup` | `setBooleanMode` -> `set_boolean_mode`, `setValue` -> `set_value`, `getValue` -> `get_value`, `getPostData` -> `get_post_data`, `setLayout` -> `set_layout`, `getLayout` -> `get_layout`, `setBreakItems` -> `set_break_items`, `setUseButton` -> `set_use_button`, `addItems` -> `add_items`, `reverse` -> `reverse`, `getItems` -> `get_items`, `getButtons` -> não há HTML no servidor, `getLabels` -> não há HTML no servidor, `setChangeAction` -> `set_change_action`, `setChangeFunction` -> `set_change_function`, `reload` -> `reload`, `enableField` -> `enable_field`, `disableField` -> `disable_field`, `clearField` -> `clear_field`, `show` -> `show` |
| `TSeekButton` | `createButton` -> não há HTML no servidor, `setSize` -> `set_size`, `setUseOutEvent` -> `set_use_out_event`, `setAction` -> `set_action`, `getAction` -> `get_action`, `setAuxiliar` -> `set_auxiliar`, `hasAuxiliar` -> `has_auxiliar`, `setExtraSize` -> o React decide a aparência, `getExtraSize` -> o React decide a aparência, `enableField` -> `enable_field`, `disableField` -> `disable_field`, `show` -> `show` |
| `TSelect` | `enableSearch` -> `enable_search`, `disableMultiple` -> `disable_multiple`, `disableTitles` -> o React decide a aparência, `setDefaultOption` -> `set_default_option`, `addItems` -> `add_items`, `reverse` -> `reverse`, `getItems` -> `get_items`, `setSize` -> `set_size`, `getSize` -> `get_size`, `setValueSeparator` -> `set_value_separator`, `setValue` -> `set_value`, `getPostData` -> `get_post_data`, `setChangeAction` -> `set_change_action`, `setChangeFunction` -> `set_change_function`, `reload` -> `reload`, `enableField` -> `enable_field`, `disableField` -> `disable_field`, `clearField` -> `clear_field`, `show` -> `show` |
| `TSlider` | `setRange` -> `set_range`, `enableField` -> `enable_field`, `disableField` -> `disable_field`, `show` -> `show` |
| `TSortList` | `setOrientation` -> `set_orientation`, `setLimit` -> `set_limit`, `setItemIcon` -> `set_item_icon`, `setSize` -> `set_size`, `setValueSeparator` -> `set_value_separator`, `setValue` -> `set_value`, `connectTo` -> `connect_to`, `addItems` -> `add_items`, `getItems` -> `get_items`, `getPostData` -> `get_post_data`, `setChangeAction` -> `set_change_action`, `setChangeFunction` -> `set_change_function`, `enableField` -> `enable_field`, `disableField` -> `disable_field`, `clearField` -> `clear_field`, `reload` -> `reload`, `show` -> `show` |
| `TSpinner` | `setRange` -> `set_range`, `getPostData` -> `get_post_data`, `setExitAction` -> `set_exit_action`, `enableField` -> `enable_field`, `disableField` -> `disable_field`, `setExitFunction` -> `set_exit_function`, `enableStepper` -> `enable_stepper`, `disableStepper` -> `disable_stepper`, `show` -> `show`, `setValue` -> `set_value` |
| `TText` | `enableVerticalResize` -> `enable_vertical_resize`, `setSize` -> `set_size`, `getSize` -> `get_size`, `setMaxLength` -> `set_max_length`, `setExitAction` -> `set_exit_action`, `setExitFunction` -> `set_exit_function`, `forceLowerCase` -> `force_lower_case`, `forceUpperCase` -> `force_upper_case`, `getPostData` -> `get_post_data`, `enableSpeechRecognition` -> depois (voz), `show` -> `show` |
| `TTime` | `setMask` -> `set_mask`, `setOption` -> o React decide a aparência, `setExitAction` -> `set_exit_action`, `setChangeAction` -> `set_change_action`, `setChangeFunction` -> `set_change_function`, `enableField` -> `enable_field`, `disableField` -> `disable_field`, `show` -> `show` |
| `TUniqueSearch` | `setValue` -> `set_value`, `getPostData` -> `get_post_data`, `getSize` -> `get_size`, `show` -> `show` |
| `TMenu` | `addMenuItem` -> `add_menu_item`, `getMenuItems` -> `get_menu_items`, `parse` -> `parse`, `show` -> `show` |
| `TMenuBar` | `newFromXML` -> `new_from_xml`, `show` -> `show` |
| `TMenuItem` | `getAction` -> `get_action`, `setAction` -> `set_action`, `getLabel` -> `get_label`, `setLabel` -> `set_label`, `getImage` -> `get_image`, `setImage` -> `set_image`, `getMenu` -> `get_menu`, `getLevel` -> `get_level`, `getLink` -> não há HTML no servidor, `setLinkClass` -> o React decide a aparência, `setMenu` -> `set_menu`, `setItemClass` -> o React decide a aparência, `setClassIcon` -> o React decide a aparência, `setTagLabel` -> o React decide a aparência, `setRightWidget` -> `set_right_widget`, `show` -> `show` |
| `TMenuParser` | `getIndexedPrograms` -> `get_indexed_programs`, `getPath` -> `get_path`, `moduleExists` -> `module_exists`, `getModules` -> `get_modules` |
| `AdiantiDatabaseWidgetTrait` | `getItemsFromModel` -> `get_items_from_model`, `getObjectsFromModel` -> `get_objects_from_model` |
| `TDBArrowStep` | `setColorColumn` -> `set_color_column`, `show` -> `show` |
| `TDBCheckGroup` | `reloadFromModel` -> `reload_from_model` |
| `TDBCheckList` | `show` -> `show` |
| `TDBCombo` | `reloadFromModel` -> `reload_from_model` |
| `TDBEntry` | `setDisplayMask` -> `set_display_mask`, `setService` -> `set_service`, `setMinLength` -> `set_min_length`, `setOperator` -> `set_operator`, `show` -> `show` |
| `TDBMultiCombo` | `enableField` -> `enable_field`, `disableField` -> `disable_field`, `clearField` -> `clear_field`, `reloadFromModel` -> `reload_from_model`, `reload` -> `reload`, `show` -> `show` |
| `TDBMultiSearch` | `setService` -> `set_service`, `disableIdSearch` -> `disable_id_search`, `enableIdTextualSearch` -> `enable_id_textual_search`, `setOperator` -> `set_operator`, `setMask` -> `set_mask`, `setFilterColumns` -> `set_filter_columns`, `setValue` -> `set_value`, `getPostData` -> `get_post_data`, `setOption` -> o React decide a aparência, `show` -> `show` |
| `TDBRadioGroup` | `reloadFromModel` -> `reload_from_model` |
| `TDBSeekButton` | `setCriteria` -> `set_criteria`, `setOperator` -> `set_operator`, `setDisplayMask` -> `set_display_mask`, `setDisplayLabel` -> `set_display_label`, `setValue` -> `set_value` |
| `TDBSelect` | `reloadFromModel` -> `reload_from_model` |
| `TDBSortList` | só o construtor |
| `TDBUniqueSearch` | `setValue` -> `set_value`, `getPostData` -> `get_post_data`, `getSize` -> `get_size`, `show` -> `show` |
| `TQuickForm` | `setClientValidation` -> não precisa: quem valida é o servidor, `getActionsContainer` -> `get_actions_container`, `getTable` -> `get_table`, `setFieldsByRow` -> `set_fields_by_row`, `getFieldsByRow` -> `get_fields_by_row`, `getContainer` -> `get_container`, `setFormTitle` -> `set_form_title`, `getInputRows` -> `get_input_rows`, `addQuickField` -> `add_quick_field`, `addQuickFields` -> `add_quick_fields`, `addQuickAction` -> `add_quick_action`, `addQuickButton` -> `add_quick_button`, `delActions` -> `del_actions`, `getActionButtons` -> `get_action_buttons`, `detachActionButtons` -> `detach_action_buttons`, `addRow` -> `add_row`, `showField` -> `show_field`, `hideField` -> `hide_field` |
| `TQuickGrid` | `addQuickColumn` -> `add_quick_column`, `addQuickAction` -> `add_quick_action` |
| `TQuickNotebookForm` | `setNotebookWrapper` -> `set_notebook_wrapper`, `setFormTitle` -> `set_form_title`, `appendPage` -> `append_page`, `addQuickAction` -> `add_quick_action`, `show` -> `show` |
| `BootstrapDatagridWrapper` | `show` -> `show` |
| `BootstrapFormBuilder` | `setClientValidation` -> não precisa: quem valida é o servidor, `enableClientValidation` -> não precisa: quem valida é o servidor, `enableCSRFProtection` -> `enable_csrf_protection`, `addExpandButton` -> `add_expand_button`, `hide` -> `hide`, `generateAria` -> não precisa: o React liga rótulo e campo sozinho, `getId` -> `get_id`, `setFieldSizes` -> `set_field_sizes`, `setFormTitle` -> `set_form_title`, `getFormTitle` -> `get_form_title`, `setPadding` -> o React decide a aparência, `setCurrentPage` -> `set_current_page`, `setProperty` -> `set_property`, `setHeaderProperty` -> não há HTML no servidor, `setName` -> `set_name`, `getName` -> `get_name`, `addField` -> `add_field`, `delField` -> `del_field`, `setFields` -> `set_fields`, `getField` -> `get_field`, `getFields` -> `get_fields`, `clear` -> `clear`, `setData` -> `set_data`, `getData` -> `get_data`, `getActions` -> `get_actions`, `validate` -> `validate`, `validateCSRFToken` -> `validate_csrf_token`, `appendPage` -> `append_page`, `setTabFunction` -> `set_tab_action`, `setTabAction` -> `set_tab_action`, `addFields` -> `add_fields`, `addContent` -> `add_content`, `validateInlineArguments` -> dentro de `add_fields`, `addAction` -> `add_action`, `addActionLink` -> `add_action_link`, `addHeaderAction` -> `add_header_action`, `addHeaderWidget` -> `add_header_widget`, `addFooterWidget` -> `add_footer_widget`, `addHeaderActionLink` -> `add_header_action_link`, `addButton` -> `add_button`, `delActions` -> `del_actions`, `getActionButtons` -> `get_action_buttons`, `setColumnClasses` -> `set_column_classes`, `render` -> `show`, `show` -> `show`, `wrapField` -> não há HTML no servidor, `showField` -> `show_field`, `hideField` -> `hide_field`, `getContents` -> `get_contents` |
| `BootstrapFormWrapper` | `setClientValidation` -> não precisa: quem valida é o servidor, `getElement` -> não há HTML no servidor, `setName` -> `set_name`, `getName` -> `get_name`, `addField` -> `add_field`, `delField` -> `del_field`, `setFields` -> `set_fields`, `getField` -> `get_field`, `getFields` -> `get_fields`, `clear` -> `clear`, `setData` -> `set_data`, `getData` -> `get_data`, `validate` -> `validate`, `show` -> `show` |
| `BootstrapNotebookWrapper` | `enablePills` -> `enable_pills`, `setTabsDirection` -> `set_tabs_direction`, `show` -> `show` |

### Diferenças de comportamento na F1

- A entrada tem etapas (unidade, código, termos, senha vencida), e a senha não volta ao navegador entre elas. O login pendente vale 10 minutos. As unidades só aparecem com a senha certa (`get_units`), que conta nas mesmas tentativas.
- Bloqueio por tentativas (`login_max_attempts`, `login_lock_minutes`) por login e IP, por login e por IP, no lugar do `sleep(2)` e do recaptcha. Na entrada, a mesma senha errada, do mesmo login e endereço, conta uma vez em 5 minutos (até 5 repetições), porque a tela confere ao sair do campo e no botão. O par fica só na memória do processo, em hash (`app/service/auth/repetidas.py`).
- Recuperação de senha: código aleatório, de uso único, com prazo (`password_reset_minutes`). No banco fica só o hash. A resposta é a mesma, exista ou não o login.
- Segundo fator: só liga depois de um código certo, e cada código vale uma vez. A chave fica cifrada no banco (AES-256-GCM, com chave derivada do `PYLAR_SEED`) e presa ao usuário. `python -m app.database` cifra as que estavam em texto. Trocar o seed obriga todos a ligar o segundo fator de novo (`sem-2fa`).
- A sessão cai quando a senha muda, quando a conta é desativada e, com `concurrent_sessions = "0"`, quando a pessoa entra em outro aparelho.

**Consultas**
- SQL sempre vai com parâmetros ligados. A opção `prep` da origem é ignorada, e o SQL com valores só existe no log, com senha e token trocados por `[REDACTED]`.
- Os filtros automáticos (exclusão lógica e `PREFILTERS`) entram com o critério de quem chama entre parênteses. Na origem, um `OR` deixava passar registro apagado ou de outra unidade. O critério recebido não é alterado.
- `{session.x}` em filtro vai como parâmetro. Sem valor na sessão, não traz nenhuma linha.
- `:[x]:` só é trocado dentro de `(SELECT` e `NOESC:`. Gravar um `TRecord` trata todo valor como dado, inclusive o que um `writer` devolve, e `TDatabase.update_data` também. Para gravar uma expressão, monte um `TSqlUpdate`.
- `NOESC:`, `(SELECT` e `:[x]:` são só para texto escrito pelo programador. Dado do usuário nunca entra ali, nem dentro do marcador: um valor com `]:` fecha o marcador antes da hora.
- Nome de coluna no INSERT e no UPDATE precisa ser um identificador, puro ou entre aspas duplas. Outro texto dá erro.
- Registro excluído logicamente não é alterado nem excluído de novo, e não entra no cache. Para mexer nele, leia com `with_trashed`.
- `TCriteria.set_properties` só aceita nome de coluna em `order`, com `asc` ou `desc`.
- `IN` com lista vazia não traz nada; `NOT IN` com lista vazia traz tudo.
- `TRepository.count` ignora `order`, `limit` e `offset`. `delete` e `update` devolvem a quantidade de linhas. `TRecord.first` e `last` pulam os registros apagados.
- Coluna com nome igual ao de um método se lê com `objeto["count"]`.
- Modelo com `PREFILTERS` não usa cache. `update` e `delete` limpam o cache das chaves.

**PostgreSQL**
- O padrão de `IDPOLICY` é `serial` (na origem, `max`): o banco numera e o código nunca se repete. `max` só para quem declarar, e política desconhecida dá erro.
- Id de coluna serial vem por `RETURNING`; a constante `SEQUENCE` não é usada.
- Gravar uma transação que já falhou lança `BancoError`, em vez de desfazer em silêncio.
- O fuso da sessão é o da aplicação. Coluna JSON chega como texto.

**Execução e segurança**
- Classe do framework e modelo (`TRecord`) não rodam por requisição, nem método que começa com `_`.
- `goto_page`, `load_page`, `post_data` e `post_exec` emitem o comando `load_page` do contrato JSON.
- Erro inesperado vai para o log com o código da requisição. A tela só mostra o detalhe em modo debug.
- `TSession` recusa id que o servidor não criou. `TAPCache` é por processo: com mais de um processo, trocar por um registro compartilhado.
- `AdiantiHttpClient` sempre confere o certificado TLS (a origem desliga) e tem limite de tempo.
- `AdiantiTemplateParser` escapa os dados da sessão.
- `TCNPJValidator` aceita o CNPJ alfanumérico de 2026.

**Não portado**
- Bancos MySQL, SQL Server, Oracle e Interbase.

### Diferenças de comportamento na F2

**Permissão (padrão: negar)**
- Classe só roda se for pública (`permission.public_classes`), se estiver em `programs` na sessão de quem entrou, ou pela regra de `set_action_verification`. A conferência vem antes de procurar a classe: a resposta não revela o que existe.
- `methods[classe][metodo] = False` na sessão tira um método. Sem isso, método público escrito na aplicação fica liberado para quem tem a classe, como na origem (ADR 0006).
- Método herdado do framework só é chamado pela rede se tiver a marca `@metodo_web`. `set_criteria` e `export_to_csv`, por exemplo, não são. Quem sobrescreve um método marcado não precisa marcar de novo.
- `delete` exige a permissão de `on_delete`; `delete_collection`, as de `on_delete_collection` e de `on_delete`.
- `AdiantiCoreApplication.execute` (REST) segue as mesmas regras do navegador. Só a linha de comando dispensa.
- Tirar o `on_reload` de uma lista tira também a abertura, a busca e a exportação.
- Pedido que nasce de um endereço (`from_url` ou GET) só roda método de leitura. Para liberar outro: `@abre_por_link`.
- Botão sem permissão sai como `{"disabled": true}`.

**Páginas**
- `TAction` recusa na montagem um método que não pode ser chamado. Dado do registro nunca é lido como modelo `{campo}`.
- Página dentro de outra não executa o método da requisição. Na origem, ele rodava duas vezes.
- `TWindow.create(...).show()` vira o comando `open_window`.

**Páginas prontas**
- A busca fica na sessão pela classe da página. Na origem é pelo modelo, e duas listas do mesmo modelo trocavam filtros. `dados_da_busca()` preenche o formulário.
- O texto digitado na busca é sempre dado, nunca SQL, mesmo depois do `filter_transformer`. Se ele precisar de SQL, devolve um `TFilter` pronto. `on_inline_edit` só aceita coluna editável e exige `key`.
- A lista só ordena pelas colunas visíveis, pelo que a página pôs no título delas, por `set_order_command` e pela ordem padrão.
- `set_criteria` também vale para editar, gravar e excluir, e existe no `TStandardForm`. Na origem só filtra o que a lista mostra. Ele é de cada página: a separação por unidade ou por dono se faz com `PREFILTERS` no modelo, que vale em todo lugar.
- Gravar com aviso rápido e ação seguinte não redesenha o formulário: responde só com os comandos, para o "voltar" do navegador reabrir o registro.
- `on_export_xls` gera `.xlsx`. No CSV, texto que o Excel leria como fórmula ganha apóstrofo.
- `TStandardSeek` recebe banco, modelo e critério em um parâmetro assinado (`assinar_busca`). A origem aceita do navegador, o que deixa ler qualquer tabela.
- `store_items` só trata a chave da sessão como id se o item já for daquele mestre.
- `AdiantiFileSaveTrait` usa `{file_id, file_name, upload_id}` no lugar de caminhos. O caminho antigo vem do banco, e só se apaga dentro da pasta do registro. O disco não faz parte da transação: arquivo apagado não volta se ela for desfeita depois.

**Engine**
- `POST /engine` exige o cabeçalho `X-Requested-With: nucleo`. Um pedido por vez em cada sessão, dentro do mesmo processo.
- Envio vale uma hora, uma vez, para a mesma sessão, página e campo. Download só com endereço assinado.
- `TAPCache.set_backend(...)` troca a memória por Redis: a classe precisa de `get`, `set`, `delete` e `clear`.
- Fora do modo debug, `general.seed` precisa ter 32 caracteres ou mais.

### Diferenças de comportamento na F3

**Geral**
- Nenhum componente gera HTML nem JavaScript. Onde a origem aceita código em texto (`TScript`, `add_function`, `exit_function`), aqui vai só o nome de uma função registrada no React.
- Classe criada no projeto a partir de um componente sai no JSON com o nome da classe do Núcleo.
- Ação de campo, de lista e de linha manda os dados do formulário e precisa ser `@staticmethod` quando a origem também exige.

**Campos**
- `TFile` e `TMultiFile` só aceitam do navegador um arquivo já guardado ou recém-enviado, com código assinado. Caminho em texto é recusado.
- `THtmlEditor` limpa o HTML ao receber e ao mostrar. O tempo e a memória da limpeza têm teto (`nucleo/util/html_seguro.py`): com formatação aberta demais, mais de 10.000 marcas ou de 100.000 `&`, fica só o texto. Acima de 1 milhão de caracteres, contando a imagem embutida, o editor recusa com aviso.
- `TRadioButton` solto sai como `TRadioGroup` de um item.
- `TCheckList` só devolve id que está na lista. Em campo de itens fixos (`TCombo` e parecidos), confira a chave antes de gravar, como na origem.
- Campo travado (`set_editable(False)`) **não é lido do pedido**: `form.get_data()` deixa o campo fora do objeto e o banco mantém o valor. Registro novo leva o valor que a página pôs. A chave primária (ou `id`, em `StdClass`) é lida mesmo travada. Se outra ação preenche o campo na tela, chame `enable_post_when_locked()` e confira o valor. Dentro de um `TFieldList` o campo travado ainda é lido, porque a linha não tem ligação com o banco.
- `TFile` e `TMultiFile` só dão endereço de download para arquivo registrado pelo próprio envio, dentro de `files.attachments_dir`. Arquivo antigo entra com `registrar_anexo`. O endereço assinado leva um código, não o caminho. `url_do_anexo(caminho, (classe, método, id))` confere o acesso a cada download.
- `define_current` (`TArrowStep`), `reload_completion` e `change_mask` (`TEntry`) recebem o nome do formulário primeiro. Na troca de itens de grupo, só `value` vale em `options`.
- `disable_field` e as outras funções de estado viram o comando `field_state`.

**`TFieldList`**
- O nome vai no construtor, e a lista entra no formulário como um campo só: `form.get_data().itens` é a lista de objetos. Os campos de dentro não entram no formulário e não levam `[]` no nome.
- `set_value` troca todas as linhas, então `form.set_data` já preenche a lista. O erro de uma linha vem como `itens.0.valor`.
- Aceita até 500 linhas por envio; `set_max_rows` troca o limite.
- `add_clone_action` pode vir antes de `add_detail`, e `make_scrollable` não depende da ordem.

**Datagrid**
- O total de `enable_total` já sai no formato pedido. Na origem a máscara só valia para o JavaScript. Com transformador na coluna, é ele que formata.
- O `Total` do rodapé e o nome do grupo no subtotal ficam na coluna antes do primeiro total.
- Coluna `total=({qtd} * {valor})` usa uma calculadora própria, sem `eval`. Conta com valor vazio devolve `None`.
- Ação sem permissão sai desligada; dentro de um grupo de ações, some.
- `append_row` e `replace_row_by_id` recebem a linha devolvida por `add_item`. A exportação em PDF leva grupos, subtotais e rodapé.

**Formulários**
- `add_fields` recebe um argumento por coluna, cada um uma lista. `row.layout`, `row.id`, `row.class_name` e `row.hidden` são atributos da linha.
- `enable_csrf_protection` usa um código por sessão e formulário, então duas abas abertas não se atrapalham. O engine já recusa pedido de outro site mesmo sem isso.
- Com um formulário dentro do outro, o código do CSRF pedido por qualquer um deles vale para o de fora. Método que só chama `get_data` precisa chamar `validate_csrf_token`.
- `TQuickForm`, `TQuickNotebookForm` e `BootstrapFormWrapper` saem como `TForm`.

**Itens do banco (`TDB*`)**
- Saem no JSON com o tipo da classe de base. Usam a transação aberta se for do mesmo banco.
- O critério recebido não é alterado. `key` e `value` são colunas; `value` também pode ser um modelo com `{campo}`.
- `TDBMultiSearch`, `TDBUniqueSearch` e `TDBSeekButton` só mostram a descrição de registro que passa no critério. Na origem, trocar a chave no navegador mostrava qualquer registro.
- `form.validate()` recusa chave que não passa no critério do campo. `disable_key_validation()` desliga a conferência naquele campo, por exemplo quando `reload` troca as opções. `TDBEntry` é texto livre e não confere.
- Banco, modelo e critério da busca vão em um parâmetro assinado, que qualquer um consegue **ler**: não ponha dado secreto no critério.
- A busca aceita até 1.000 chaves por pedido, confere o mínimo de letras no servidor e trata `%` e `_` como texto comum.

**Recipientes e menu**
- `TPageWrapper` sai como `TPageFrame`. `menu.xml` com `DOCTYPE` é recusado.
- Câmera, assinatura e leitura por voz ficam para depois.

### Diferenças de comportamento na F4

**Peças (`widget/util`)**
- Modelo de item (`set_item_template`, `set_template_path`, título e conteúdo) é lido como marcação antes da troca de `{campo}`. O valor entra só como texto, mesmo que tenha `<b>`. Dado de pessoa entra por `{campo}`, nunca somado ao texto do modelo.
- Arquivo do servidor em `THyperLink` e `TImage` só com `Path`, e vira download assinado. Na origem, qualquer texto igual a um caminho existente virava download.
- `add_function` e ação em texto são o nome de uma função registrada no cliente. Código JavaScript em texto não roda.
- `TTextDisplay.set_style_property` só aceita cor, tamanho, alinhamento, largura, negrito, itálico e sublinhado.
- `TDropDown.add_action_group` põe o grupo com título na mesma lista, sem submenu. `set_pull_side`, `height` e o `form` de `add_post_action` não têm efeito. Não há `get_button`.
- `TCardView`: o rótulo e o ícone da ação são os mesmos em todos os cartões.
- `TFullCalendar.set_option` só aceita `height` e `businessHours`. `render_popover` devolve um dicionário para usar como título em `add_event` (igual no `TGantt`). O serviço de `set_reload_action` confere o período com `get_interval` e devolve `get_events()` por `devolver_dados`.
- `TGantt.set_interval`: 31/01 mais um mês é o último dia de fevereiro (no PHP passa para março).
- `TTreeView.set_transformer` recebe o item (`key`, `label`, `icon`), não o elemento HTML.
- `TSourceCode` não tem `insert_row_numbers`: a numeração e as cores são do cliente. `TExceptionView` só mostra as chamadas em modo debug, sem o valor dos argumentos.

**Gráficos (`widget/chart`)**
- `set_palette` lê a seção `palettes` da configuração. `set_colors` é novo. Valor que não é número dá erro; `None` é "sem dado".

**Modelo (`THtmlRenderer`)**
- Não existem `disable_html_conversion`, `|raw` (vira variável comum) nem `RAW:`. Quem precisa de marcação passa um componente.
- Tag e atributo fora da lista permitida somem, inclusive `on*`. Do `style` só fica o de texto: cor, letra, tamanho, altura da linha e alinhamento (`nucleo/util/estilo_seguro.py`). Seção desligada não sai do servidor.
- `evaluate`, `date_format`, `number_format` e `{% set %}` são calculados no servidor. `get_contents` devolve o HTML com os valores escapados; nele, tabela e campo viram só texto.

**Serviços (`service`)**
- `AdiantiMultiSearchService` e `AdiantiAutocompleteService` recebem tudo em `params.signed`, feito por `assinar(...)`. Do navegador só se lê `value`. Na origem é um md5 com semente fixa no código.
- `AdiantiMultiSearchService` devolve `[[chave, rótulo]]`, e `value` em lista busca pelas chaves.
- `AdiantiRecordService` só filtra, ordena e grava as colunas que mostra (`ATTRIBUTES` ou as do modelo), com operadores de uma lista fechada e valor sempre como dado. `delete_all` sem filtro e `PUT` sem `id` dão erro. `handle` exige a permissão do método que escolher.
- `AdiantiUploaderService.show` virou `guardar`, usado por `/engine/upload`.

## Template: classes de `app/`

Mesmo nome e mesma pasta da origem, em `app/`. Aqui só entra o que já foi feito.

| Pasta | Classes | Status |
|---|---|---|
| `model/admin` | `SystemGroup`, `SystemGroupProgram`, `SystemPermission`, `SystemPreference`, `SystemProgram`, `SystemProgramMethodRole`, `SystemRole`, `SystemUnit`, `SystemUser`, `SystemUserGroup`, `SystemUserOldPassword`, `SystemUserProgram`, `SystemUserRole`, `SystemUserUnit` | pronto (com teste) |
| `model/communication/documents` | `SystemDocument`, `SystemDocumentBookmark`, `SystemDocumentGroup`, `SystemDocumentUser`, `SystemFolder`, `SystemFolderBookmark`, `SystemFolderGroup`, `SystemFolderUser` | pronto (com teste) |
| `model/communication/messages` | `SystemMessage`, `SystemMessageTag` | pronto (com teste) |
| `model/communication/pages` | `SystemWikiPage`, `SystemWikiShareGroup`, `SystemWikiTag` | pronto (com teste) |
| `model/communication/posts` | `SystemPost`, `SystemPostComment`, `SystemPostLike`, `SystemPostShareGroup`, `SystemPostTag` | pronto (com teste) |
| `model/communication/schedule` | `SystemSchedule` | pronto (com teste) |
| `model/communication` | `SystemNotification` | pronto (com teste) |
| `model/log` | `SystemAccessLog`, `SystemAccessNotificationLog`, `SystemAuthLog` (novo), `SystemChangeLog`, `SystemChangeLogTrait`, `SystemRequestLog`, `SystemScheduleLog`, `SystemSqlLog` | pronto (com teste) |
| `lib/menu` | `AdiantiMenuBuilder` (junta o `AdiantiNavBarParser`) | pronto (com teste) |
| `lib/validator` | `TDateValidator`, `TStrongPasswordValidator` | pronto (com teste) |
| `lib/util` | `ApplicationTranslator`, `MailService`, `TMail`, `EmailTemplate` (novo: modelo de app/resources com o valor sempre escapado) | pronto (com teste) |
| `lib/util` | `totp` (novo: segundo fator, RFC 6238), `cifra` (novo: segredo no banco) | pronto (com teste) |
| `model/admin` | `SystemLoginAttempt`, `SystemPasswordReset` (novos) | pronto (com teste) |
| `service/log` | `SystemAccessLogService`, `SystemAccessNotificationLogService`, `SystemAuthLogService` (novo), `SystemChangeLogService`, `SystemRequestLogService`, `SystemSqlLogService` | pronto (com teste) |
| `service/auth` | `ApplicationAuthenticationService`, `SystemLoginAttemptService`, `SystemPasswordService`, `SystemTwoFactorService` | pronto (com teste) |
| `service/system` | `SystemHookService`, `SystemPermissionService`, `SystemScheduleService` | pronto (com teste) |
| `service/jobs` | `SystemAccessNotificationJob`, `MyExampleJob` | pronto (com teste) |
| `service/system` | `SystemProgramService` | pronto (com teste) |
| `control` | `CommonPage`, `WelcomeView` | pronto (com teste) |
| `control/public` | `PublicView`, `SystemConcurrentAccessView`, `SystemInvalidAccessView` | pronto (com teste) |
| `control/admin` (entrada) | `LoginForm`, `EmptyPage`, `SystemPasswordRenewalForm`, `SystemPasswordResetForm`, `SystemRequestPasswordResetForm`, `SystemRegistrationForm` | pronto (com teste e navegador) |
| `control/admin` | `SystemAdministrationDashboard`, `SystemGroupForm`, `SystemGroupList`, `SystemPreferenceForm`, `SystemProfile2FAForm`, `SystemProfileForm`, `SystemProfileView`, `SystemProgramForm`, `SystemProgramList`, `SystemRoleForm`, `SystemRoleList`, `SystemUnitForm`, `SystemUnitList`, `SystemUnitUserForm`, `SystemUnitUsersList`, `SystemUserForm`, `SystemUserList`, `SystemPHPErrorLogView` | pronto (com teste e navegador) |
| `control/log` | `SystemAccessLogList`, `SystemAuthLogList` (novo), `SystemChangeLogView`, `SystemLogDashboard`, `SystemRequestLogList`, `SystemRequestLogView`, `SystemScheduleLogList`, `SystemSessionVarsView`, `SystemSqlLogList` | pronto (com teste e navegador) |
| `control/communication`, `control/admin` | `SystemNotificationDropdown`, `SystemNotificationFormView`, `SystemNotificationList`, `SystemMessageDropdown`, `SystemMessageForm`, `SystemMessageFormView`, `SystemMessageList`, `SystemMessageTagForm`, `SystemContactsList` | pronto (com teste) |
| `control/communication/pages` | `SystemWikiForm`, `SystemWikiList`, `SystemWikiPagePicker`, `SystemWikiSearchList`, `SystemWikiView` | pronto (com teste) |
| `control/communication/posts` | `SystemPostCommentForm`, `SystemPostCommentList`, `SystemPostFeedView`, `SystemPostForm`, `SystemPostList` | pronto (com teste) |
| `control/communication/schedule` | `SystemScheduleForm`, `SystemScheduleList` | pronto (com teste) |
| `control/communication/documents` | `SystemDocumentFormWindow`, `SystemDocumentShareForm`, `SystemDriveDocumentCreateForm`, `SystemDriveDocumentUploadForm`, `SystemDriveList`, `SystemFolderForm`, `SystemFolderFormView`, `SystemFolderShareForm`, `SystemTextDocumentEditor` | pronto (com teste) |
| `control/admin` | `SystemInformationView` (junta o `SystemPHPInfoView`), `SystemDataBrowser`, `SystemFilesDiff` | pronto (com teste e navegador) |
| `service/system` | `AdiantiFileHashGeneratorService`, `SystemDatabaseInformationService` | pronto (com teste) |
| `control`, `control/admin` | `SearchBox`, `SystemSupportForm`, `SystemPermissionController` | pronto (com teste e navegador) |
| `control/admin`, `service/system` | `SystemThemeController`, `SystemThemeService` (novos: guardam o tema de cada pessoa) | pronto (com teste e navegador) |
| `templates/adminbs5` | No React, em `lib/nucleo-react/casca`: `Casca`, `Menu`, `PaginasEmAbas`, `Suspenso`, `tema`. O painel Trace fica em `lib/nucleo-react/ui/dialog/Trace.tsx` | pronto (com teste e navegador) |
| `config/translations.json` | Seis idiomas. Os textos do Núcleo ficam em `lib/nucleo/core/_mensagens.py` e `_mensagens_fr_de_it.py`, e os do React em `lib/nucleo-react/util/traducoes.json` | pronto (com teste) |
| `control/admin` e outros | `SystemSQLPanel`, `SystemDatabaseExplorer`, `SystemTableList`, `SystemModulesCheckView`, `SystemPHPInfoView`, `WelcomeDashboardView` | não será portado (desativado) |

As oito telas que faltavam, e o que foi decidido em cada uma:

| Tela da origem | Aqui | Por quê |
|---|---|---|
| `SearchBox` | portada | Busca na barra do topo, ligada por `template.navbar.has_program_search`. Só mostra o que está no menu e a pessoa pode abrir, conferido de novo ao escolher. No celular some: o menu já tem a dele |
| `SystemSupportForm` | portada, com e-mail simulado | "Abrir chamado", no menu da pessoa, com `template.navbar.has_support_form` e o e-mail de suporte nas Preferências. O e-mail diz quem pediu (na origem não diz) e o texto não vai para os logs. O anexo sai do servidor depois do envio: a caixa de saída guarda só nome e tamanho. Cada pessoa, também quem administra, abre até 5 por hora (`communication.max_tickets_per_hour`), com texto de até 50 KB e anexos que caibam no espaço livre dela. Com `has_support_form = "0"` a tela e o envio respondem 403 |
| `SystemPermissionController` | portada | `reload_permissions` recarrega o que a pessoa da sessão pode fazer, para quem chama por ação própria. O menu da pessoa usa o do `LoginForm`, como na origem |
| `SystemSQLPanel` | não | Segurança: rodaria qualquer comando no banco, por cima das permissões e dos logs |
| `SystemDatabaseExplorer` | não | Segurança: abriria toda tabela, com hash de senha e texto particular. O `SystemDataBrowser` só lê e esconde essas partes |
| `SystemTableList` | não | Segurança: é a lista de tabelas do explorador |
| `SystemPHPInfoView` | não | Só existe em PHP. O equivalente é o `SystemInformationView` (Informações do servidor) |
| `SystemModulesCheckView` | não | Só existe em PHP: confere extensões dele. O equivalente também é o `SystemInformationView` |

Ficaram de fora do template: autenticação por LDAP (dá para plugar outra em `permission.auth_service`), `Recaptcha` (chama serviço de fora; o bloqueio por tentativas ocupa o lugar), `SystemTemplateMigrationJob` (as migrações fazem isso) e `MyExampleService`.

### REST

| Origem | Aqui | Status |
|---|---|---|
| `rest-secure.php.dist` (vira o `rest.php`) | `nucleo/engine/rest.py`, rota `/rest`, ligada por `criar_app(..., autenticar_rest=...)` | pronto (com teste) |
| `ApplicationAuthenticationRestService` | mesmo nome. `getToken` -> `get_token`; novos: `revoke_token`, `revoke_all_tokens` | pronto (com teste) |
| `ApplicationAuthenticationService.fromToken` | `from_token`; novo: `create_token` | pronto (com teste) |
| `RecordServiceExample` | mesmo nome, com as unidades | pronto (com teste) |
| sem par | `SystemRestToken`, `SystemRestTokenService` | pronto (com teste) |

O que muda em relação à origem:
- **O código não é um JWT.** O da origem vale até vencer, mesmo com a senha trocada, e quem descobre o `seed` fabrica um para qualquer conta. Aqui ele é sorteado, o banco guarda só o hash, e cada pedido confere a pessoa e as permissões dela na hora.
- **Só Bearer.** A chave única (`Basic`, com `rest_key` ou `REST_KEY` na classe) não entrou: não diz quem pede, e as permissões são por pessoa. A opção `general.rest_key` saiu do `application.toml`.
- **A entrada confere o que a tela confere:** tentativas, segundo fator (`code`) e unidade (`unit_id`). Termos por aceitar e senha vencida se resolvem no navegador. Login e senha só no corpo do pedido.
- **Só classe que herda de `AdiantiRestService`**, e só com o programa liberado. Tela não roda por aqui.
- **`GET` só lê.** Método próprio que só lê leva `@abre_por_link`; os outros pedem `POST`.
- **`POST` nunca escolhe o código:** o `id` recebido é ignorado e o registro é sempre novo. Alterar é só por `PUT` ou `PATCH`, com `id` que existe (404).
- **`delete_all` pede a permissão de `delete`; `load_all` e `count_all`, a de `load`.** Quem pode gravar e não pode ler recebe só o `id` de volta.
- **`delete_all` apaga um por um**, pelo `delete` do modelo: as regras dele valem e o log de alterações guarda o que havia. Passou de `MAX_LIMIT` (1000), recusa. `load_all` sem `limit` devolve até `MAX_LIMIT`.
- **`get_scope`, `on_create` e `on_before_remove`** são ganchos novos do `AdiantiRecordService`. O primeiro diz que registros a pessoa alcança. O `RecordServiceExample` usa os três: só as unidades da própria pessoa, e nada para quem está na conta de outra.
- **Código recusado ou derrubado é apagado:** reativar a conta ou desligar o segundo fator não o traz de volta.
- **Criar um código gera o aviso de acesso** (`notification_login`), como entrar pela tela.
- **Pedido recusado entra no log de requisições**, com o código HTTP (`response_status`, também nas telas). Ficam fora o que passou do limite por endereço, que encheria o banco, e o corpo que nem é JSON ou é grande demais.
- **Filtro:** até 50, com até 1000 valores somando as listas. Malformado ou sem sentido para a coluna, 400.
- **Limite de pedidos** por pessoa e por endereço, em `[rest]`: passou, 429 com `Retry-After`. A conta fica na memória de cada processo.
- **Resposta** no formato da origem, `{"status", "data"}`, com o código HTTP certo: 400, 401, 403, 404, 409, 429 ou 500, este sem detalhe.
- Endereço amigável, como `/users/3` do `htaccess-dist`, não entrou: use `/rest?class=...&id=3`.

### Banco e configuração

- `python -m app.database`, na raiz do projeto, cria ou atualiza os três bancos. Na primeira vez mostra a senha do `admin`, uma única vez. `python -m app.database nova-senha LOGIN` troca a senha de alguém.
- Migrações em `app/database/migracoes/<banco>/NNNN_nome.sql`. O mesmo arquivo serve ao PostgreSQL e ao SQLite. Migração aplicada não muda: o executor compara o hash e recusa. Cada banco migra dentro de uma transação.
- `python -m app.database sem-2fa LOGIN` desliga o segundo fator de quem perdeu o celular. `nova-senha` também desbloqueia o login.
- Agenda: chamar `python -m comando "class=SystemScheduleService&method=run"` a cada minuto (cron ou Agendador de Tarefas).
- Páginas, notícias, curtidas e comentários: só do que está ativo e compartilhado com um grupo da pessoa. A origem abre e comenta qualquer uma pelo código. Quem administra a wiki vê todas.
- `SystemPostForm` ganhou o campo Ativo: na origem a notícia nova fica sem valor e não aparece para ninguém.
- `TCombo` corta a chave no `::`, como na origem. O cadastro de agendamento usa `Classe.metodo`, e o servidor confere a escolha: o `TCombo` não recusa opção inventada.
- Documentos: abrir, baixar, favoritar e ver propriedades exigem acesso; mudar, mover, compartilhar e excluir são só do dono. A origem grava qualquer campo que vier no pedido, favorita e abre propriedades sem conferir e baixa por um código md5 do caminho.
- Só se cria ou move para uma pasta própria. Na origem o documento posto na pasta de outra pessoa não aparece para a dona.
- O PDF é baixado, não abre na tela. Texto, HTML e imagem abrem. A busca é uma só, e olha todas as pastas da visão aberta.
- Restaurar algo cuja pasta também está na lixeira devolve para a raiz: na origem ele continua invisível.
- Em produção, preencher `general.url`: é dele que sai o link de recuperação de senha e o `Host` aceito pelo servidor. Quem sobe o servidor chama `app.partida.iniciar()` antes de `criar_app`.
- Configuração em `app/config/*.toml`, menus em `menu*.xml`, textos em `app/config/translations.json` (pt, en, es).

### Diferenças de comportamento no template (dados)

**Entrada e senha**
- Não existe senha padrão nem o usuário `user` da origem. Senhas usam scrypt, inclusive as anteriores (na origem, md5). Hash bcrypt ou md5 de um banco antigo não é aceito: a pessoa precisa de uma senha nova.
- `SystemUser.authenticate` recusa também quem não está ativo, e só diz isso a quem acertou a senha. Login errado e senha errada têm a mesma mensagem e o mesmo tempo.
- O login é único no banco. `clone_user` cria `login-clone`, sem senha, segundo fator nem aceite dos termos (a origem copia tudo, com o mesmo login).

**Consultas**
- Os modelos filtram com `onde(...)`, que trata o valor sempre como dado. Com `where`, um login digitado como `(SELECT ...` viraria SQL.
- `get_in_groups` e `get_all_programs` não repetem quem está em dois grupos. Relação vazia devolve `None`, não um objeto em branco.
- `SystemPreference.set_preference` cria a preferência que não existe.

**Comunicação**
- `SystemFolder.get_folders(userid, grupos)` filtra em todos os níveis. A origem mostrava as subpastas de todos, e tudo a quem não tem grupo.
- `has_permission` de pasta e de documento funciona na raiz e olha os grupos em todos os níveis.
- Apagar notícia, página e mensagem apaga junto curtidas, comentários e marcadores.
- A Comunicação separa as unidades (`app/model/communication/alcance.py`): a pessoa só vê nos Contatos, manda mensagem e compartilha com quem divide uma unidade com ela. Quem é de `admin_groups` alcança todos, e o que compartilha chega a todos. Vale na leitura: compartilhar com um grupo só atinge quem o dono alcança, e sair da unidade corta o que já estava compartilhado. Quem recebeu uma mensagem sempre pode responder a quem mandou e a quem recebeu junto (`sending_id`, `on_reply_all`), mesmo de outra unidade. Só a resposta: mensagem nova e encaminhada seguem a regra. A mensagem aberta mostra todos os que a receberam. Com `multiunit` desligado, todos se alcançam. Os Contatos não mostram o endereço. Wiki e notícias seguem por grupo. Na origem todos veem todos.
- Cada pessoa tem um espaço (`communication.user_quota_mb`, 100 MB) para documentos, lixeira e anexos que mandou. O anexo conta uma vez, mesmo para várias pessoas. O texto da mensagem não conta: quem encheu o espaço ainda escreve, sem anexo. A mensagem vai para no máximo `communication.max_recipients` pessoas (50), cada uma uma vez. Cada pessoa manda até `communication.max_messages_per_hour` mensagens por hora (30), com as respostas, e a mandada a várias pessoas conta uma vez. Quem administra não tem esse limite. Zero tira qualquer um dos três. Os documentos de quem foi excluído passam a contar para quem os recebeu.
- O link de um documento só vale enquanto a pessoa tem acesso: parar de compartilhar, mandar para a lixeira ou sair da unidade derruba na hora.
- `SystemPostComment.get_html_content` mostra a foto de quem comentou, ou a reserva.

**Log**
- Senha, token e segredo aparecem como `[REDACTED]`. O código da sessão só entra nos logs como hash (sha256).
- Permissão ou unidade retirada vale na próxima requisição: `check_session` compara, em uma consulta, um retrato das permissões com o da sessão e recarrega se mudou. Quem perde a unidade em que está sai do sistema. A sessão dura no máximo `permission.session_max_hours` (12).
- `AdiantiCoreApplication.set_session_verification` (novo) confere a sessão antes da casca, da página, do envio e do download. O template liga em `partida.py`.
- `system_auth_log` guarda bloqueios, trocas de senha e mudanças do segundo fator, com data, endereço e a conta atingida. O que foi digitado nunca entra.
- Os modelos de Administração usam `SystemChangeLogTrait`, desligado na origem. As telas gravam só a ligação que mudou (`app/model/ligacoes.py`), e o valor de preferência secreta vira `[REDACTED]`. Por isso `python -m app.database` migra os três bancos antes de criar os dados.
- Todo link de senha vale até o prazo, e a troca da senha anula todos. Pedir outro não anula o anterior: um estranho cancelaria o link da pessoa.
- `SystemTwoFactorService.begin(password)` pede a senha atual. Ligar ou desligar o segundo fator derruba as outras sessões da pessoa e avisa por e-mail.
- O bloqueio por tentativas depende do endereço de quem pede. Atrás de proxy, rode o uvicorn com `--proxy-headers --forwarded-allow-ips=<endereço do proxy>`: sem isso todos dividem o mesmo endereço e se bloqueiam. O agendador apaga as contas vencidas.
- Os nomes que guardam segredo (`senha`, `pin`, `cvv`, `codigo` e outros, também colados, como `accesskey` e `chaveapi`) estão em `nucleo/core/sigilo.py`, uma lista só para os logs de SQL, de alterações e de requisições. Em página pública o log de requisição guarda só os nomes dos campos.
- O que se escreve na Comunicação não vai para os logs: o de requisição guarda só os nomes dos campos e o `id` das telas de `control/communication`, e o de SQL só o tipo e a tabela. As tabelas são as criadas pelas migrações de `communication` (`app/model/communication/particular.py`), em qualquer banco, e "Dados do banco" usa a mesma lista. Linhas gravadas antes disso ficam como estavam.
- O log de requisição guarda uma lista fechada de cabeçalhos e corta o corpo em 20.000 caracteres. O de SQL liga com `slog = "SystemSqlLogService"` no banco desejado.
- A agenda roda cada tarefa no máximo uma vez por minuto, mesmo com duas chamadas juntas, e só classes de job. O domingo funciona (a origem procurava o dia 8).
- Todos os modelos numeram pelo banco (`serial`). Com `max`, duas gravações juntas pegariam o mesmo id, e quem chega herdaria o código do último excluído. `app/database/numeracao.py` põe a numeração acima de todo código que os três bancos ainda citam.
- Excluir uma pessoa (`app/model/communication/saida.py`): documentos e pastas passam para o administrador (quem exclui, se administra; senão, o primeiro ativo), em "Arquivos de Fulano". O que ela compartilhou continua só para as unidades que ela tinha (`system_unit_ids`), mesmo que o novo dono salve o compartilhamento de novo. Avisos, favoritos, comentários e compartilhamentos dela são apagados. A mensagem fica com a outra ponta e some quando as duas saem. Notícia e página ficam, sem autor. Excluir um grupo apaga os compartilhamentos com ele.
- `system_sql_changes` virou a tabela `migracao`, em cada banco.

**Telas (`control/admin` e `control/log`)**
- A unidade é escolhida no formulário de entrada, como na origem. A lista chega ao sair da senha (`on_exit_password`), e não do login; senha errada deixa a lista vazia, sem dizer por quê. Com Enter na senha, o formulário recebe a lista e pede a confirmação. Não há recaptcha nem unidade no cadastro público.
- A gestão é por unidade (`system_user_unit.manager`, marcada no cadastro do usuário) e vale para a unidade em que a pessoa entrou. O gestor só alcança quem está nela, tem todas as unidades geridas por ele, não administra nada, por grupo, programa direto ou papel, e tem todos os grupos e papéis dentro de `allowed_unit_groups` e `allowed_unit_roles`. Fora disso a pessoa nem aparece na lista dele. Tela que dá acesso conta como administração mesmo fora de `admin_groups` (`SystemUnitManagerService`).
- O gestor só dá os grupos e papéis de `permission.allowed_unit_groups` e `allowed_unit_roles`, e nunca muda os próprios. De fábrica o grupo é só o 2 ("Usuários", o Standard da origem), e papel nenhum. O que a tela não mostra fica como está. A cópia que ele faz leva só a unidade atual e o que ele pode dar.
- A unidade principal precisa ser uma das unidades da pessoa. Tirar a unidade tira o acesso na hora.
- O sistema recusa a mudança que o deixaria sem um administrador ativo que grave usuários e grupos (`app/model/administradores.py`).
- Ninguém exclui, desativa ou entra como o próprio usuário. Entrar como outra pessoa começa uma sessão nova, com o prazo da anterior, e não encadeia. O topo mostra quem abriu a conta (no celular, uma faixa com o botão de volta), o menu do usuário tem a volta, e os logs guardam essa pessoa em `impersonated_by`. A sessão cai se quem abriu for desativado, trocar a senha ou não puder mais entrar naquela conta, conferido a cada pedido: perdeu a gestão ou a tela, ou a pessoa ganhou administração ou grupo que o gestor não dá. "Desbloquear login" é novo.
- A própria senha e o próprio e-mail só mudam no Perfil, com a senha atual. Para trocar os de outra pessoa, quem administra ou gere digita a própria senha.
- O e-mail é único no banco, sem diferenciar maiúsculas. Em um banco antigo com repetidos, a migração 0006 deixa com quem está ativo há mais tempo, e `python -m app.database` mostra quem ficou sem. A troca fica em `system_auth_log` e avisa o endereço antigo, sem mostrar o novo. A cópia de um usuário fica sem e-mail.
- `SystemPreferenceForm` nunca devolve a senha do SMTP. Ela é gravada com `cifra`, no contexto `CONTEXTO_DA_SENHA`: quem for enviar e-mail usa `decifrar`. Em branco mantém a atual. Trocar servidor, porta ou usuário sem digitar a senha apaga a guardada, para ela não ir a outro servidor. `smtp_auth` em "Não" também apaga. O envio, quando existir, precisa exigir TLS.
- `SystemProgramForm` só aceita método que o navegador pode chamar. `SystemProgramService.get_cron_service_class_entries` lista só classes de `AdiantiJob`.
- As listas buscam sem diferenciar maiúsculas nos dois bancos. Nenhuma lista de log exclui registro, e todas começam pelo mais novo.
- `SystemPHPErrorLogView` mostra o arquivo de avisos e erros do servidor Python (`general.error_log`, padrão `tmp/erros.log`), ligado em `servidor.py`.
- `SystemSessionVarsView` tem lista fechada de variáveis: marcas de senha e o segredo do 2FA não aparecem.
- `python -m app.database` não grava no log de SQL: `slog = "SystemSqlLogService"` pode ser ligado antes ou depois dele.

**Ferramentas do administrador e páginas públicas**
- O painel SQL e o explorador do banco não existem aqui: dariam acesso direto aos dados. Eles e os outros programas sem tela estão em `DESATIVADOS` (`app/database/dados_iniciais.py`). Não entram no cadastro, no menu nem na lista, e a migração 0004 tira de um banco já criado. Os ids dos outros não mudam.
- "Abrir", na lista de programas, só aparece quando a tela existe e quem está olhando pode abri-la.
- "Informações do servidor", "Dados do banco" e "Arquivos alterados" exigem um grupo de `admin_groups`, mesmo para quem recebeu o programa (`TelaDeAdministrador`). Nenhuma grava nada.
- "Informações do servidor" não mostra chave, endereço de banco, usuário nem caminho de pasta.
- "Dados do banco" esconde as colunas secretas e não busca nem ordena por elas: o resultado contaria o segredo aos poucos.
- "Arquivos alterados" compara com o registro feito por `python -m arquivos`. Rode a cada publicação.
- Com `user_register` ou `reset_password` desligado, a página some do menu público, mostra um aviso e recusa o envio.

**E-mail e validadores**
- `TMail` não tem SMTP: `send()` grava em `system_mail_outbox` (modelo `SystemMailOutbox`, novo). O link de senha não vai para o banco nem para o log de SQL: a mensagem inteira fica só em `general.mail_dir`, por uma hora (`MailService.send(..., secret=codigo)`). Do anexo ficam nome e tamanho.
- `SystemInformationView` mede o servidor com `psutil` (`SystemServerInformationService`). Não mostra nome da máquina, usuário, endereço de rede nem pasta do sistema.
- `TElement.set_popover` é o `popover`/`poptitle`/`popcontent` da origem. O conteúdo é nó, nunca HTML em texto.
- `TDateValidator` confere a máscara inteira e aceita vazio. `TStrongPasswordValidator` pede 10 caracteres (a origem, 6) e recusa palavra comum com enfeite, como `Senha@1234`. A lista está em `app/config/senhas-comuns.txt`.

**Configuração**
- `debug` e o cadastro público (`user_register`) começam desligados. `general.seed` vem da variável `PYLAR_SEED`.
- "Logout" sai do `menu.xml` e vai para `user.menu` da casca. Os menus não têm as páginas de exemplo repetidas.
