"""Teste do counter64: duas metades, carry registrado, leitura certa."""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from tests.python.unittests.checks import check_equal
from tests.python.unittests.dut import Dut

MASK32 = 0xFFFFFFFF


async def start(dut: Dut) -> None:
    """Inicie o clock e solte o reset depois de duas bordas.

    Parameters
    ----------
    dut : Dut
        Projeto sob teste.
    """
    cocotb.start_soon(Clock(dut.i_clk, 10, unit="ns").start())
    dut.i_inc.value = 0
    dut.i_we_lo.value = 0
    dut.i_we_hi.value = 0
    dut.i_wdata.value = 0
    dut.i_rst.value = 1
    for _ in range(2):
        await RisingEdge(dut.i_clk)
    await Timer(1, unit="ns")
    dut.i_rst.value = 0


def value(dut: Dut) -> int:
    """Retorne o valor de 64 bits mostrado pelas duas metades.

    Parameters
    ----------
    dut : Dut
        Projeto sob teste.

    Returns
    -------
    int
        A metade alta seguida da baixa.
    """
    return (int(dut.o_hi.value) << 32) | int(dut.o_lo.value)


async def step(
    dut: Dut,
    inc: int = 0,
    we_lo: int | None = None,
    we_hi: int | None = None,
) -> int:
    """Aplique uma borda de clock e retorne o valor de 64 bits.

    Parameters
    ----------
    dut : Dut
        Projeto sob teste.
    inc : int, optional
        Valor de i_inc, por padrão 0.
    we_lo : int or None, optional
        Escrita na metade baixa; None não escreve.
    we_hi : int or None, optional
        Escrita na metade alta; None não escreve.

    Returns
    -------
    int
        O valor de 64 bits depois da borda.
    """
    dut.i_inc.value = inc
    dut.i_we_lo.value = int(we_lo is not None)
    dut.i_we_hi.value = int(we_hi is not None)
    dut.i_wdata.value = we_lo if we_lo is not None else (we_hi or 0)
    await RisingEdge(dut.i_clk)
    await Timer(1, unit="ns")
    dut.i_inc.value = 0
    dut.i_we_lo.value = 0
    dut.i_we_hi.value = 0
    return value(dut)


async def check_wrap_pulse(dut: Dut) -> None:
    """Estoure um contador cheio e cheque o pulso de um ciclo.

    Parameters
    ----------
    dut : Dut
        Projeto sob teste.

    Raises
    ------
    AssertionError
        Quando a checagem falha.
    """
    check_equal(int(dut.o_wrap.value), 0, "o_wrap before the sum")
    check_equal(await step(dut, inc=1), 0, "the counter wraps to zero")
    check_equal(int(dut.o_wrap.value), 1, "no pulse on the wrap")
    check_equal(await step(dut), 0)
    check_equal(int(dut.o_wrap.value), 0, "the pulse lasted two cycles")


@cocotb.test()
async def test_reset_and_hold(dut: Dut) -> None:
    """Cheque o valor de reset e que o valor se mantém sem i_inc."""
    await start(dut)
    check_equal(value(dut), 0)
    for _ in range(3):
        check_equal(await step(dut), 0, "no increment without i_inc")


@cocotb.test()
async def test_counts_one_per_enabled_cycle(dut: Dut) -> None:
    """Cheque que cada ciclo habilitado soma um."""
    await start(dut)
    for n in range(1, 20):
        check_equal(await step(dut, inc=1), n)


@cocotb.test()
async def test_the_read_is_coherent_across_the_carry(dut: Dut) -> None:
    """Cheque que a leitura é o contador ideal em todo ciclo."""
    await start(dut)
    await step(dut, we_lo=0xFFFFFFFD)
    await step(dut, we_hi=0x00000007)
    expected = (7 << 32) | 0xFFFFFFFD
    check_equal(value(dut), expected)
    for _ in range(6):
        expected += 1
        check_equal(await step(dut, inc=1), expected)
    check_equal(expected >> 32, 8)


@cocotb.test()
async def test_the_carry_crosses_idle_cycles(dut: Dut) -> None:
    """Cheque que um wrap e ciclos ociosos somam a metade alta."""
    await start(dut)
    await step(dut, we_lo=MASK32)
    check_equal(await step(dut, inc=1), 1 << 32)
    for _ in range(3):
        check_equal(await step(dut), 1 << 32)


@cocotb.test()
async def test_a_write_wins_over_the_increment(dut: Dut) -> None:
    """Cheque que a escrita vence o incremento do mesmo ciclo."""
    await start(dut)
    check_equal(await step(dut, inc=1, we_lo=0x1234), 0x1234)
    check_equal(await step(dut, inc=1, we_hi=0x55) >> 32, 0x55)
    check_equal((await step(dut, inc=1, we_lo=0x10)) & MASK32, 0x10)


@cocotb.test()
async def test_a_low_write_on_the_wrap_cycle_makes_no_carry(
    dut: Dut,
) -> None:
    """Cheque que uma escrita baixa no wrap não deixa carry."""
    await start(dut)
    await step(dut, we_lo=MASK32)
    check_equal(await step(dut, inc=1, we_lo=0), 0)
    check_equal(await step(dut), 0)


@cocotb.test()
async def test_a_high_write_drops_the_pending_carry(dut: Dut) -> None:
    """Cheque que uma escrita alta descarta o carry pendente."""
    await start(dut)
    await step(dut, we_lo=MASK32)
    await step(dut, inc=1)  # Dá a volta; o carry fica pendente.
    check_equal(value(dut), 1 << 32)
    check_equal(
        await step(dut, we_hi=0x20),
        0x20 << 32,
        "the write wins over the pending carry",
    )
    check_equal(await step(dut), 0x20 << 32)


@cocotb.test()
async def test_reset_clears_both_halves_and_the_carry(dut: Dut) -> None:
    """Cheque que o reset limpa as duas metades e o carry."""
    await start(dut)
    await step(dut, we_lo=MASK32)
    await step(dut, inc=1)
    dut.i_rst.value = 1
    await RisingEdge(dut.i_clk)
    await Timer(1, unit="ns")
    dut.i_rst.value = 0
    check_equal(value(dut), 0)
    check_equal(await step(dut), 0)


@cocotb.test()
async def test_the_full_width_wrap_pulses_once(dut: Dut) -> None:
    """Cheque o pulso de o_wrap no estouro dos 64 bits."""
    await start(dut)
    await step(dut, we_lo=MASK32)
    await step(dut, we_hi=MASK32)
    await check_wrap_pulse(dut)


@cocotb.test()
async def test_a_low_half_carry_is_not_a_wrap(dut: Dut) -> None:
    """Cheque que só o vai-um da metade baixa não pulsa o_wrap."""
    await start(dut)
    await step(dut, we_lo=MASK32)
    check_equal(await step(dut, inc=1), 1 << 32)
    check_equal(int(dut.o_wrap.value), 0)


@cocotb.test()
async def test_a_write_of_zero_is_not_a_wrap(dut: Dut) -> None:
    """Cheque que zerar o contador por escrita não pulsa o_wrap."""
    await start(dut)
    await step(dut, we_lo=MASK32)
    await step(dut, we_hi=MASK32)
    await step(dut, inc=1, we_lo=0)
    check_equal(int(dut.o_wrap.value), 0, "pulse on the low write")
    await step(dut, inc=1, we_hi=0)
    check_equal(value(dut), 1)
    check_equal(int(dut.o_wrap.value), 0, "pulse on the high write")
