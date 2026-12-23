from nucleo.database import TRecord


class Sala(TRecord):
    TABLENAME = "sala"
    PRIMARYKEY = "id"
    IDPOLICY = "max"
