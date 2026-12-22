from nucleo.database import TRecord


class Reserva(TRecord):
    TABLENAME = "reserva"
    PRIMARYKEY = "id"
    IDPOLICY = "max"
