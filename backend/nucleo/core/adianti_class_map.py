"""Mapa das classes do framework: nome -> módulo:classe. Cada fase acrescenta as suas.

Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
Modificado em 2026: portado de PHP para Python por Erik Zilli.
"""

from __future__ import annotations

_PACOTES: dict[str, dict[str, str]] = {
    "base": {
        "AdiantiFileSaveTrait": "adianti_file_save_trait",
        "AdiantiMasterDetailTrait": "adianti_master_detail_trait",
        "AdiantiStandardCollectionTrait": "adianti_standard_collection_trait",
        "AdiantiStandardControlTrait": "adianti_standard_control_trait",
        "AdiantiStandardFormListTrait": "adianti_standard_form_list_trait",
        "AdiantiStandardFormTrait": "adianti_standard_form_trait",
        "AdiantiStandardListExportTrait": "adianti_standard_list_export_trait",
        "AdiantiStandardListTrait": "adianti_standard_list_trait",
        "TStandardForm": "tstandard_form",
        "TStandardFormList": "tstandard_form_list",
        "TStandardList": "tstandard_list",
        "TStandardSeek": "tstandard_seek",
    },
    "control": {
        "AdiantiController": "adianti_controller",
        "AdiantiPageControlTrait": "adianti_page_control_trait",
        "TAction": "taction",
        "TPage": "tpage",
        "TWindow": "twindow",
    },
    "core": {
        "AdiantiApplicationConfig": "adianti_application_config",
        "AdiantiApplicationLoader": "adianti_application_loader",
        "AdiantiClassMap": "adianti_class_map",
        "AdiantiCoreApplication": "adianti_core_application",
        "AdiantiCoreLoader": "adianti_core_loader",
        "AdiantiCoreTranslator": "adianti_core_translator",
        "AdiantiHelpers": "adianti_helpers",
        "AdiantiTemplateParser": "adianti_template_parser",
    },
    "database": {
        "TConnection": "tconnection",
        "TCriteria": "tcriteria",
        "TDatabase": "tdatabase",
        "TExpression": "texpression",
        "TFilter": "tfilter",
        "TRecord": "trecord",
        "TRepository": "trepository",
        "TSqlDelete": "tsql_delete",
        "TSqlInsert": "tsql_insert",
        "TSqlMultiInsert": "tsql_multi_insert",
        "TSqlSelect": "tsql_select",
        "TSqlStatement": "tsql_statement",
        "TSqlUpdate": "tsql_update",
        "TTransaction": "ttransaction",
    },
    "http": {"AdiantiHttpClient": "adianti_http_client"},
    "log": {
        "AdiantiLoggerInterface": "adianti_logger_interface",
        "TLogger": "tlogger",
        "TLoggerHTML": "tlogger_html",
        "TLoggerSTD": "tlogger_std",
        "TLoggerTPL": "tlogger_tpl",
        "TLoggerTXT": "tlogger_txt",
        "TLoggerXML": "tlogger_xml",
    },
    "registry": {
        "AdiantiRegistryInterface": "adianti_registry_interface",
        "TAPCache": "tapcache",
        "TSession": "tsession",
    },
    "service": {
        "AdiantiAutocompleteService": "adianti_autocomplete_service",
        "AdiantiJob": "adianti_job",
        "AdiantiMultiSearchService": "adianti_multi_search_service",
        "AdiantiRecordService": "adianti_record_service",
        "AdiantiRestService": "adianti_rest_service",
        "AdiantiUploaderService": "adianti_uploader_service",
    },
    "util": {
        "AdiantiStringConversion": "adianti_string_conversion",
        "AdiantiTemplateHandler": "adianti_template_handler",
    },
    "widget.base": {"TElement": "telement", "TScript": "tscript", "TStyle": "tstyle"},
    "widget.container": {
        "TAccordion": "taccordion",
        "TExpander": "texpander",
        "TFrame": "tframe",
        "THBox": "thbox",
        "TJQueryDialog": "tjquery_dialog",
        "TNotebook": "tnotebook",
        "TPageFrame": "tpage_frame",
        "TPageWrapper": "tpage_wrapper",
        "TPanel": "tpanel",
        "TPanelGroup": "tpanel_group",
        "TScroll": "tscroll",
        "TTable": "ttable",
        "TTableCell": "ttable_cell",
        "TTableRow": "ttable_row",
        "TVBox": "tvbox",
    },
    "widget.datagrid": {
        "TDataGrid": "tdatagrid",
        "TDataGridAction": "tdatagrid_action",
        "TDataGridActionGroup": "tdatagrid_action_group",
        "TDataGridColumn": "tdatagrid_column",
        "TPageNavigation": "tpage_navigation",
    },
    "widget.dialog": {
        "TAlert": "talert",
        "TInputDialog": "tinput_dialog",
        "TMessage": "tmessage",
        "TQuestion": "tquestion",
        "TToast": "ttoast",
    },
    "widget.menu": {
        "TMenu": "tmenu",
        "TMenuBar": "tmenu_bar",
        "TMenuItem": "tmenu_item",
        "TMenuParser": "tmenu_parser",
    },
    "widget.form": {
        "AdiantiFormInterface": "adianti_form_interface",
        "AdiantiWidgetInterface": "adianti_widget_interface",
        "TArrowStep": "tarrow_step",
        "TButton": "tbutton",
        "TCheckButton": "tcheck_button",
        "TCheckGroup": "tcheck_group",
        "TCheckList": "tcheck_list",
        "TColor": "tcolor",
        "TCombo": "tcombo",
        "TDate": "tdate",
        "TDateTime": "tdate_time",
        "TEntry": "tentry",
        "TField": "tfield",
        "TFieldList": "tfield_list",
        "TModalForm": "tmodal_form",
        "TFile": "tfile",
        "TForm": "tform",
        "TFormSeparator": "tform_separator",
        "THidden": "thidden",
        "THtmlEditor": "thtml_editor",
        "TIcon": "ticon",
        "TLabel": "tlabel",
        "TLikertScale": "tlikert_scale",
        "TMultiCombo": "tmulti_combo",
        "TMultiEntry": "tmulti_entry",
        "TMultiFile": "tmulti_file",
        "TMultiSearch": "tmulti_search",
        "TNumeric": "tnumeric",
        "TPassword": "tpassword",
        "TRadioButton": "tradio_button",
        "TRadioGroup": "tradio_group",
        "TSeekButton": "tseek_button",
        "TSelect": "tselect",
        "TSlider": "tslider",
        "TSortList": "tsort_list",
        "TSpinner": "tspinner",
        "TText": "ttext",
        "TTime": "ttime",
        "TUniqueSearch": "tunique_search",
    },
    "widget.chart": {
        "TBarChart": "tbar_chart",
        "TChartBase": "tchart_base",
        "TLineChart": "tline_chart",
        "TNumericIndicator": "tnumeric_indicator",
        "TPieChart": "tpie_chart",
    },
    "widget.template": {"THtmlRenderer": "thtml_renderer"},
    "widget.util": {
        "TActionLink": "taction_link",
        "TBarcodeDisplay": "tbarcode_display",
        "TBreadCrumb": "tbread_crumb",
        "TCalendar": "tcalendar",
        "TCardView": "tcard_view",
        "TDropDown": "tdrop_down",
        "TExceptionView": "texception_view",
        "TFullCalendar": "tfull_calendar",
        "TGantt": "tgantt",
        "THyperLink": "thyper_link",
        "TIconView": "ticon_view",
        "TImage": "timage",
        "TKanban": "tkanban",
        "TMiniLoader": "tmini_loader",
        "TPageStep": "tpage_step",
        "TPillBar": "tpill_bar",
        "TProgressBar": "tprogress_bar",
        "TQRCodeDisplay": "tqr_code_display",
        "TSourceCode": "tsource_code",
        "TTextDisplay": "ttext_display",
        "TTimeline": "ttimeline",
        "TTreeView": "ttree_view",
        "TXMLBreadCrumb": "txml_bread_crumb",
    },
    "widget.wrapper": {
        "AdiantiDatabaseWidgetTrait": "adianti_database_widget_trait",
        "TDBArrowStep": "tdb_arrow_step",
        "TDBCheckGroup": "tdb_check_group",
        "TDBCheckList": "tdb_check_list",
        "TDBCombo": "tdb_combo",
        "TDBEntry": "tdb_entry",
        "TDBMultiCombo": "tdb_multi_combo",
        "TDBMultiSearch": "tdb_multi_search",
        "TDBRadioGroup": "tdb_radio_group",
        "TDBSeekButton": "tdb_seek_button",
        "TDBSelect": "tdb_select",
        "TDBSortList": "tdb_sort_list",
        "TDBUniqueSearch": "tdb_unique_search",
        "TQuickForm": "tquick_form",
        "TQuickGrid": "tquick_grid",
        "TQuickNotebookForm": "tquick_notebook_form",
    },
    "wrapper": {
        "BootstrapDatagridWrapper": "bootstrap_datagrid_wrapper",
        "BootstrapFormBuilder": "bootstrap_form_builder",
        "BootstrapFormWrapper": "bootstrap_form_wrapper",
        "BootstrapNotebookWrapper": "bootstrap_notebook_wrapper",
    },
    "validator": {
        "TCNPJValidator": "tcnpj_validator",
        "TCPFValidator": "tcpf_validator",
        "TEmailValidator": "temail_validator",
        "TFieldValidator": "tfield_validator",
        "TMaxLengthValidator": "tmax_length_validator",
        "TMaxValueValidator": "tmax_value_validator",
        "TMinLengthValidator": "tmin_length_validator",
        "TMinValueValidator": "tmin_value_validator",
        "TNumericValidator": "tnumeric_validator",
        "TRequiredListValidator": "trequired_list_validator",
        "TRequiredValidator": "trequired_validator",
        "TStrippedTextMaxLengthValidator": "tstripped_text_max_length_validator",
        "TStrippedTextMinLengthValidator": "tstripped_text_min_length_validator",
    },
}


class AdiantiClassMap:
    @staticmethod
    def get_map() -> dict[str, str]:
        return {
            classe: f"nucleo.{pacote}.{modulo}:{classe}"
            for pacote, classes in _PACOTES.items()
            for classe, modulo in classes.items()
        }

    @staticmethod
    def get_allowed_classes() -> list[str]:
        """Classes do framework que o navegador pode chamar."""
        return [
            "AdiantiAutocompleteService",
            "AdiantiMultiSearchService",
            "AdiantiUploaderService",
            "TStandardSeek",
        ]

    @classmethod
    def get_internal_classes(cls) -> list[str]:
        permitidas = cls.get_allowed_classes()
        return [classe for classe in cls.get_map() if classe not in permitidas]

    @staticmethod
    def get_aliases() -> dict[str, str]:
        return {"TAdiantiCoreTranslator": "AdiantiCoreTranslator"}
