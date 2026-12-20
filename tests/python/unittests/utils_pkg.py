"""Teste das funções combinacionais do utils_pkg (via utils_pkg_tb)."""

import cocotb
from cocotb.triggers import Timer

from tests.python.unittests.checks import (
    check_equal,
    check_true,
    pseudo_random,
)
from tests.python.unittests.dut import Dut
from tests.python.unittests.variants import simulate


async def apply(dut: Dut, a: int, b: int = 0) -> None:
    """Aplique os dois operandos e espere as saídas se estabilizarem.

    Parameters
    ----------
    dut : Dut
        Projeto sob teste.
    a : int
        Primeiro operando.
    b : int, optional
        Segundo operando, por padrão 0.
    """
    dut.i_a.value = a
    dut.i_b.value = b
    await Timer(1, unit="ns")


def reverse8(value: int) -> int:
    """Retorne value com seus 8 bits em ordem invertida.

    Parameters
    ----------
    value : int
        Valor de 8 bits.

    Returns
    -------
    int
        O valor com os bits invertidos.
    """
    return int(format(value, "08b")[::-1], 2)


ALL_ONES = 0xFF


@cocotb.test()
async def test_reverse_vector(dut: Dut) -> None:
    """Inverta a ordem dos bits de um vetor de 8 bits."""
    for a in (0x00, 0x01, 0x80, 0xA5, 0xFF, 0x12):
        await apply(dut, a)
        check_equal(int(dut.o_reverse.value), reverse8(a), hex(a))


@cocotb.test()
async def test_reductions(dut: Dut) -> None:
    """Reduza um vetor de 8 bits com OR e com AND."""
    for a in (0x00, 0x01, 0x80, 0xFF, 0x7F, 0xFE, 0x55):
        await apply(dut, a)
        check_equal(int(dut.o_reduce_or.value), int(a != 0), hex(a))
        check_equal(int(dut.o_reduce_and.value), int(a == ALL_ONES), hex(a))


@cocotb.test()
async def test_comparisons(dut: Dut) -> None:
    """Compare pares, depois converta e escolha conforme a == b."""
    operands = pseudo_random(3, 200, 8)
    pairs = [(0, 0), (0xFF, 0xFF), (0xFF, 0xFE), (0x80, 0x00), (1, 3)]
    pairs += list(zip(operands[::2], operands[1::2], strict=True))
    for a, b in pairs:
        await apply(dut, a, b)
        check_equal(int(dut.o_equal_dyn.value), int(a == b), (hex(a), hex(b)))
        check_equal(int(dut.o_equals.value), int(a == b), (hex(a), hex(b)))
        check_equal(int(dut.o_not_equals.value), int(a != b), (hex(a), hex(b)))
        check_equal(int(dut.o_to_sl.value), int(a == b), (hex(a), hex(b)))
        check_equal(int(dut.o_pick_nat.value), int(a == b), (hex(a), hex(b)))
        check_equal(int(dut.o_pick_bool.value), int(a != b), (hex(a), hex(b)))
        check_equal(int(dut.o_pick_same.value), 0, (hex(a), hex(b)))


@cocotb.test()
async def test_power_of_two(dut: Dut) -> None:
    """Reconheça as potências de dois e tome o logaritmo exato."""
    for a in range(1, 256):
        await apply(dut, a)
        is_pow2 = a & (a - 1) == 0
        check_equal(int(dut.o_is_pow2.value), int(is_pow2), str(a))
        expected = a.bit_length() - 1 if is_pow2 else 15
        check_equal(int(dut.o_log2.value), expected, str(a))


@cocotb.test()
async def test_zero_is_not_a_power_of_two(dut: Dut) -> None:
    """Verifique que zero não é potência de dois nem tem logaritmo."""
    await apply(dut, 0)
    check_equal(int(dut.o_is_pow2.value), 0)
    check_equal(int(dut.o_log2.value), 15)


@cocotb.test()
async def test_values_near_the_integer_limit(dut: Dut) -> None:
    """Calcule o logaritmo perto do maior integer sem estouro."""
    await apply(dut, 0)
    check_equal(int(dut.o_log2_above.value), 31)
    check_equal(int(dut.o_log2_high.value), 31)
    check_equal(int(dut.o_pow2_big.value), 1)
    check_equal(int(dut.o_pow2_above.value), 0)


@cocotb.test()
async def test_reductions_of_an_empty_vector(dut: Dut) -> None:
    """Devolva o elemento neutro ao reduzir um vetor vazio."""
    await apply(dut, 0)
    check_equal(int(dut.o_null_or.value), 0)
    check_equal(int(dut.o_null_and.value), 1)


# Testbench que compara dois vetores de larguras diferentes.
MISMATCH = """
library ieee;
use ieee.std_logic_1164.all;
use work.utils_pkg.all;

entity width_tb is
end entity width_tb;

architecture rtl of width_tb is
begin
    proc_compare : process is
        variable result : std_logic;
    begin
        result := {function}("{a}", "{b}");
        wait;
    end process proc_compare;
end architecture rtl;
"""


@cocotb.test()
async def test_comparisons_reject_different_widths(dut: Dut) -> None:
    """Falhe quando equals e not_equals recebem larguras diferentes."""
    del dut
    for function in ("equals", "not_equals"):
        for a, b in (("00", "1100"), ("1100", "00")):
            source = MISMATCH.format(function=function, a=a, b=b)
            status, output = simulate(
                "width_tb", ("src/utils_pkg.vhd",), text=source
            )
            check_true(status != 0, f"{function}({a}, {b}) was accepted")
            check_true(f"{function}: a e b" in output, output)
