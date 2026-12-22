"""Páginas prontas (TStandard*) e as partes delas, para compor em outras páginas."""

from nucleo.base.adianti_file_save_trait import AdiantiFileSaveTrait
from nucleo.base.adianti_master_detail_trait import AdiantiMasterDetailTrait
from nucleo.base.adianti_standard_collection_trait import AdiantiStandardCollectionTrait
from nucleo.base.adianti_standard_control_trait import AdiantiStandardControlTrait
from nucleo.base.adianti_standard_form_list_trait import AdiantiStandardFormListTrait
from nucleo.base.adianti_standard_form_trait import AdiantiStandardFormTrait
from nucleo.base.adianti_standard_list_export_trait import AdiantiStandardListExportTrait
from nucleo.base.adianti_standard_list_trait import AdiantiStandardListTrait
from nucleo.base.tstandard_form import TStandardForm
from nucleo.base.tstandard_form_list import TStandardFormList
from nucleo.base.tstandard_list import TStandardList
from nucleo.base.tstandard_seek import TStandardSeek

__all__ = [
    "AdiantiFileSaveTrait",
    "AdiantiMasterDetailTrait",
    "AdiantiStandardCollectionTrait",
    "AdiantiStandardControlTrait",
    "AdiantiStandardFormListTrait",
    "AdiantiStandardFormTrait",
    "AdiantiStandardListExportTrait",
    "AdiantiStandardListTrait",
    "TStandardForm",
    "TStandardFormList",
    "TStandardList",
    "TStandardSeek",
]
