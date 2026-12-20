"""Funções auxiliares compartilhadas pelos testes cocotb."""


def check_equal(
    actual: object, expected: object, message: object = ""
) -> None:
    """Levante AssertionError quando actual difere de expected.

    Parameters
    ----------
    actual : object
        Valor obtido.
    expected : object
        Valor esperado.
    message : object, optional
        Contexto do erro, por padrão vazio.

    Raises
    ------
    AssertionError
        Quando a checagem falha.
    """
    if actual != expected:
        raise AssertionError(f"{actual!r} != {expected!r}: {message}")


def check_true(condition: object, message: object = "") -> None:
    """Levante AssertionError quando condition é falsa.

    Parameters
    ----------
    condition : object
        Condição que deve valer.
    message : object, optional
        Contexto do erro, por padrão vazio.

    Raises
    ------
    AssertionError
        Quando a checagem falha.
    """
    if not condition:
        raise AssertionError(message)


def pseudo_random(seed: int, count: int, bits: int) -> list[int]:
    """Retorne count inteiros determinísticos com a largura dada.

    Usa um gerador xorshift64, para que os vetores sejam reproduzíveis
    sem recorrer ao gerador `random`, inadequado para uso criptográfico.

    Parameters
    ----------
    seed : int
        Semente; o zero vale 1.
    count : int
        Quantidade de valores.
    bits : int
        Largura de cada valor.

    Returns
    -------
    list of int
        Os valores, na ordem em que saem.
    """
    state = seed or 1
    mask64 = (1 << 64) - 1
    values: list[int] = []
    for _ in range(count):
        state ^= (state << 13) & mask64
        state ^= state >> 7
        state ^= (state << 17) & mask64
        values.append(state & ((1 << bits) - 1))
    return values


class Prng:
    """Gere estímulos reproduzíveis com um xorshift64 determinístico.

    Parameters
    ----------
    seed : int
        Semente da sequência, truncada em 64 bits; o zero vale 1.
    """

    state: int

    def __init__(self, seed: int) -> None:
        self.state = (seed & ((1 << 64) - 1)) or 1

    def getrandbits(self, bits: int) -> int:
        """Retorne um inteiro com a largura de bits dada.

        Parameters
        ----------
        bits : int
            Largura do valor, de 0 a 64.

        Returns
        -------
        int
            O próximo valor da sequência.
        """
        mask64 = (1 << 64) - 1
        self.state ^= (self.state << 13) & mask64
        self.state ^= self.state >> 7
        self.state ^= (self.state << 17) & mask64
        return (self.state >> (64 - bits)) if bits else 0

    def choice(self, sequence: tuple[int, ...]) -> int:
        """Retorne um elemento da sequência.

        Parameters
        ----------
        sequence : tuple of int
            Valores possíveis.

        Returns
        -------
        int
            O elemento sorteado.
        """
        return sequence[self.getrandbits(32) % len(sequence)]
