"""Teste do onehot_decoder: a entrada n ergue só o bit n da saída."""

import cocotb
from cocotb.triggers import Timer

from tests.python.unittests.checks import check_equal
from tests.python.unittests.dut import Dut


@cocotb.test()
async def test_raises_one_output_per_input(dut: Dut) -> None:
    """Erga exatamente uma das oito saídas por entrada."""
    for n in range(8):
        dut.i_d.value = n
        await Timer(1, unit="ns")
        check_equal(int(dut.o_d.value), 1 << n, n)
