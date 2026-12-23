"""Exceções do Núcleo. Na origem tudo é `Exception`; aqui há tipos para o engine distinguir os casos."""


class NucleoError(Exception):
    """Erro com mensagem já traduzida, própria para mostrar ao usuário."""


class ValidacaoError(NucleoError):
    """Valor recusado por um validador de campo.

    Vindo de `TForm.validate`, traz o nome do formulário e os erros de cada campo.
    """

    def __init__(self, mensagem: str, form: str = "", campos: dict[str, list[str]] | None = None) -> None:
        super().__init__(mensagem)
        self.form = form
        self.campos = campos or {}


class NaoAutenticadoError(NucleoError):
    """Precisa entrar no sistema (HTTP 401)."""


class PedidoInvalidoError(NucleoError):
    """Pedido malformado, que a tela nunca manda (HTTP 400)."""


class PermissaoNegadaError(NucleoError):
    """Entrou, mas não pode (HTTP 403)."""


class NaoEncontradoError(NucleoError):
    """Classe ou método que não existe ou não é público (HTTP 404)."""


class MuitosPedidosError(NucleoError):
    """Passou do limite (HTTP 429). `espera` em segundos, quando se sabe."""

    def __init__(self, mensagem: str, espera: int | None = None) -> None:
        super().__init__(mensagem)
        self.espera = espera


class BancoError(NucleoError):
    """Erro vindo do driver do banco. `sqlstate` só existe no PostgreSQL."""

    def __init__(self, mensagem: str, sqlstate: str | None = None) -> None:
        super().__init__(mensagem)
        self.sqlstate = sqlstate
