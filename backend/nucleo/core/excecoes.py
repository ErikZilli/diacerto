"""Exceções do Núcleo. Na origem tudo é `Exception`; aqui há tipos para o engine distinguir os casos."""


class NucleoError(Exception):
    """Erro com mensagem já traduzida, própria para mostrar ao usuário."""


class ValidacaoError(NucleoError):
    """Valor recusado por um validador de campo."""


class BancoError(NucleoError):
    """Erro vindo do driver do banco. `sqlstate` só existe no PostgreSQL."""

    def __init__(self, mensagem: str, sqlstate: str | None = None) -> None:
        super().__init__(mensagem)
        self.sqlstate = sqlstate
