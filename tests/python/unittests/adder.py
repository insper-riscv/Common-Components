"""Teste do adder: o_d = (i_a + i_b) mod 2**32."""

import cocotb
from cocotb.triggers import Timer

from tests.python.unittests.checks import check_equal, pseudo_random
from tests.python.unittests.dut import Dut

MASK = (1 << 32) - 1
CORNERS = [
    (0, 0),
    (1, 2),
    (0xFFFFFFFF, 1),
    (0x80000000, 0x80000000),
    (0xFFFFFFFF, 0xFFFFFFFF),
]


async def add(dut: Dut, a: int, b: int) -> int:
    """Aplique os dois operandos e retorne a soma lida de o_d.

    Parameters
    ----------
    dut : Dut
        Projeto sob teste.
    a : int
        Primeiro operando.
    b : int
        Segundo operando.

    Returns
    -------
    int
        A soma lida de o_d.
    """
    dut.i_a.value = a
    dut.i_b.value = b
    await Timer(1, unit="ns")
    return int(dut.o_d.value)


@cocotb.test()
async def test_sums_and_wraps_around(dut: Dut) -> None:
    """Some os operandos de canto, com overflow circular em 32 bits."""
    for a, b in CORNERS:
        check_equal(await add(dut, a, b), (a + b) & MASK, (hex(a), hex(b)))


@cocotb.test()
async def test_random_operands(dut: Dut) -> None:
    """Some 200 pares de operandos aleatórios com semente fixa."""
    operands = pseudo_random(7, 400, 32)
    for a, b in zip(operands[::2], operands[1::2], strict=True):
        check_equal(await add(dut, a, b), (a + b) & MASK, (hex(a), hex(b)))
