"""Teste do mux_2x1: i_sel = n passa i_dn."""

import cocotb
from cocotb.triggers import Timer

from tests.python.unittests.checks import check_equal
from tests.python.unittests.dut import Dut


@cocotb.test()
async def test_selects_each_input(dut: Dut) -> None:
    """Passe cada uma das duas entradas em sequência."""
    dut.i_d0.value = 0x12
    dut.i_d1.value = 0x34
    for sel, expected in ((0, 0x12), (1, 0x34)):
        dut.i_sel.value = sel
        await Timer(1, unit="ns")
        check_equal(int(dut.o_d.value), expected, sel)
