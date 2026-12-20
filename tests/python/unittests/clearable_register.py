"""Teste do clearable_register: clear síncrono com prioridade."""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from tests.python.unittests.checks import check_equal
from tests.python.unittests.dut import Dut


async def start(dut: Dut) -> None:
    """Inicie o clock e limpe o registrador.

    Parameters
    ----------
    dut : Dut
        Projeto sob teste.
    """
    cocotb.start_soon(Clock(dut.i_clk, 10, unit="ns").start())
    dut.i_clear.value = 1
    dut.i_enable.value = 0
    dut.i_d.value = 0
    await RisingEdge(dut.i_clk)
    dut.i_clear.value = 0
    await Timer(1, unit="ns")


async def clock_in(dut: Dut, value: int, enable: int, clear: int) -> int:
    """Aplique as entradas por uma borda e retorne o_d depois dela.

    Parameters
    ----------
    dut : Dut
        Projeto sob teste.
    value : int
        Valor de i_d.
    enable : int
        Valor de i_enable.
    clear : int
        Valor de i_clear.

    Returns
    -------
    int
        O valor de o_d depois da borda.
    """
    dut.i_d.value = value
    dut.i_enable.value = enable
    dut.i_clear.value = clear
    await RisingEdge(dut.i_clk)
    await Timer(1, unit="ns")
    return int(dut.o_d.value)


@cocotb.test()
async def test_writes_only_when_enabled(dut: Dut) -> None:
    """Escreva na borda somente enquanto i_enable estiver alto."""
    await start(dut)
    check_equal(await clock_in(dut, 0xABCD, 1, 0), 0xABCD)
    check_equal(await clock_in(dut, 0x1111, 0, 0), 0xABCD)


@cocotb.test()
async def test_clear_needs_a_clock_edge_and_beats_the_write(
    dut: Dut,
) -> None:
    """Limpe só na borda, vencendo uma escrita simultânea."""
    await start(dut)
    await clock_in(dut, 0xFFFF, 1, 0)
    dut.i_clear.value = 1
    await Timer(1, unit="ns")
    check_equal(int(dut.o_d.value), 0xFFFF, "cleared before the edge")
    result = await clock_in(dut, 0x1234, 1, 1)
    check_equal(result, 0, "the write won over the clear")


@cocotb.test()
async def test_clear_does_not_need_the_enable(dut: Dut) -> None:
    """Limpe com i_clear alto e i_enable baixo."""
    await start(dut)
    check_equal(await clock_in(dut, 0xABCD, 1, 0), 0xABCD)
    check_equal(
        await clock_in(dut, 0x1234, 0, 1), 0, "the clear needed the enable"
    )
