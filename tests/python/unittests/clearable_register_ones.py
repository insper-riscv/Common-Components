"""Teste do clearable_register com clear_value = '1' (enche de uns)."""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from tests.python.unittests.checks import check_equal
from tests.python.unittests.dut import Dut


@cocotb.test()
async def test_clear_fills_with_ones(dut: Dut) -> None:
    """Encha o registrador de uns no clear e depois escreva normal."""
    cocotb.start_soon(Clock(dut.i_clk, 10, unit="ns").start())
    dut.i_enable.value = 1
    dut.i_d.value = 0x0000
    dut.i_clear.value = 1
    # A primeira borda pode anteceder os valores aplicados.
    await RisingEdge(dut.i_clk)
    await RisingEdge(dut.i_clk)
    await Timer(1, unit="ns")
    check_equal(int(dut.o_d.value), 0xFFFF)
    dut.i_clear.value = 0
    await RisingEdge(dut.i_clk)
    await Timer(1, unit="ns")
    check_equal(int(dut.o_d.value), 0x0000, "the write after the clear failed")
    # O clear também vale sem a habilitação de escrita.
    dut.i_enable.value = 0
    dut.i_clear.value = 1
    await RisingEdge(dut.i_clk)
    await Timer(1, unit="ns")
    check_equal(int(dut.o_d.value), 0xFFFF, "the clear needed the enable")
