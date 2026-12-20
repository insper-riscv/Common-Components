"""Teste do onehot_decoder: a entrada n ergue só o bit n da saída."""

import cocotb
from cocotb.triggers import Timer

from tests.python.unittests.checks import check_equal, check_true
from tests.python.unittests.dut import Dut
from tests.python.unittests.variants import simulate

SOURCES = ("src/utils_pkg.vhd", "src/onehot_decoder.vhd")


@cocotb.test()
async def test_raises_one_output_per_input(dut: Dut) -> None:
    """Erga exatamente uma das oito saídas por entrada."""
    for n in range(8):
        dut.i_d.value = n
        await Timer(1, unit="ns")
        check_equal(int(dut.o_d.value), 1 << n, n)


@cocotb.test()
async def test_num_inputs_outside_the_range_fails(dut: Dut) -> None:
    """Recuse num_inputs igual a 0 ou acima de 30, e aceite 1."""
    del dut
    status, output = simulate("onehot_decoder", SOURCES, ("num_inputs=1",))
    check_equal(status, 0, output)
    for value, message in ((0, "no mínimo 1"), (31, "not in range")):
        status, output = simulate(
            "onehot_decoder", SOURCES, (f"num_inputs={value}",)
        )
        check_true(status != 0, f"num_inputs={value} was accepted")
        check_true(message in output, output)
