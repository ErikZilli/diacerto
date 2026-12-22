from nucleo.database import TRecord


class Negocio(TRecord):
    TABLENAME = "negocio"
    PRIMARYKEY = "id"
    IDPOLICY = "max"
