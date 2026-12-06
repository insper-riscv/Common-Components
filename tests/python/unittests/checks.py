"""Funções auxiliares compartilhadas pelos testes cocotb."""


def check_equal(
    actual: object, expected: object, message: object = ""
) -> None:
    """Levante AssertionError quando actual difere de expected."""
    if actual != expected:
        raise AssertionError(f"{actual!r} != {expected!r}: {message}")


def check_true(condition: object, message: object = "") -> None:
    """Levante AssertionError quando condition é falsa."""
    if not condition:
        raise AssertionError(message)


def pseudo_random(seed: int, count: int, bits: int) -> list[int]:
    """Retorne count inteiros determinísticos com a largura dada.

    Usa um gerador xorshift64, para que os vetores sejam reproduzíveis
    sem recorrer ao gerador `random`, inadequado para uso criptográfico.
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
    """Gere estímulos reproduzíveis com um xorshift64 determinístico."""

    def __init__(self, seed: int) -> None:
        """Inicie a sequência a partir de uma semente."""
        self.state = (seed & ((1 << 64) - 1)) or 1

    def getrandbits(self, bits: int) -> int:
        """Retorne um inteiro com a largura de bits dada."""
        mask64 = (1 << 64) - 1
        self.state ^= (self.state << 13) & mask64
        self.state ^= self.state >> 7
        self.state ^= (self.state << 17) & mask64
        return (self.state >> (64 - bits)) if bits else 0

    def choice(self, sequence: tuple[int, ...]) -> int:
        """Retorne um elemento da sequência."""
        return sequence[self.getrandbits(32) % len(sequence)]
