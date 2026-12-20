"""Sequências de preparo e checagem comuns a vários testes."""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer

from tests.python.unittests.checks import check_equal
from tests.python.unittests.dut import Dut


async def start_register(dut: Dut) -> None:
    """Inicie o clock e solte o reset depois de um pulso.

    Parameters
    ----------
    dut : Dut
        Projeto sob teste.
    """
    cocotb.start_soon(Clock(dut.i_clk, 10, unit="ns").start())
    dut.i_rst.value = 1
    dut.i_enable.value = 0
    dut.i_d.value = 0
    await Timer(1, unit="ns")
    dut.i_rst.value = 0


async def check_each_input_selected(dut: Dut, values: list[int]) -> None:
    """Aplique values em i_d0..i_dn e cheque i_sel = n passando i_dn.

    Parameters
    ----------
    dut : Dut
        Projeto sob teste.
    values : list of int
        Valor de cada entrada, na ordem do seletor.

    Raises
    ------
    AssertionError
        Quando a checagem falha.
    """
    for i, v in enumerate(values):
        dut[f"i_d{i}"].value = v
    for sel, expected in enumerate(values):
        dut.i_sel.value = sel
        await Timer(1, unit="ns")
        check_equal(int(dut.o_d.value), expected, sel)
