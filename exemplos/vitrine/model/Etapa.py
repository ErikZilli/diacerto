from nucleo.database import TRecord


class Etapa(TRecord):
    TABLENAME = "etapa"
    PRIMARYKEY = "id"
    IDPOLICY = "max"
