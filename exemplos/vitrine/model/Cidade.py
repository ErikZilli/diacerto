from nucleo.database import TRecord


class Cidade(TRecord):
    TABLENAME = "cidade"
    PRIMARYKEY = "id"
    IDPOLICY = "max"
