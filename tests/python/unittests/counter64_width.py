"""Teste do counter64 com largura abaixo de 64 bits.

A metade baixa guarda min(width, 32) bits e a alta guarda o resto. O
que se escreve é truncado à largura e os bits acima dela leem zero. A
largura vem da entrada do tests.json.
"""

import cocotb

from tests.python.unittests.checks import Prng, check_equal, check_true
from tests.python.unittests.counter64 import (
    MASK32,
    check_wrap_pulse,
    start,
    step,
    value,
)
from tests.python.unittests.dut import Dut


def _masks(dut: Dut) -> tuple[int, int, int]:
    """Retorne a largura e as máscaras das metades baixa e alta."""
    width = int(dut.width.value)
    lo_mask = (1 << min(width, 32)) - 1
    hi_mask = (1 << max(width - 32, 0)) - 1
    return width, lo_mask, hi_mask


@cocotb.test()
async def test_the_value_wraps_at_the_width(dut: Dut) -> None:
    """Cheque que o contador volta a zero na sua largura."""
    await start(dut)
    width, lo_mask, hi_mask = _masks(dut)
    full = (1 << width) - 1
    await step(dut, we_lo=lo_mask)
    if hi_mask:
        await step(dut, we_hi=hi_mask)
    check_equal(value(dut), full)
    await check_wrap_pulse(dut)


@cocotb.test()
async def test_a_write_keeps_only_the_bits_that_fit(dut: Dut) -> None:
    """Cheque que a escrita mantém só os bits que cabem na largura."""
    await start(dut)
    _, lo_mask, hi_mask = _masks(dut)
    check_equal(await step(dut, we_lo=MASK32), lo_mask)
    check_equal(await step(dut, we_hi=MASK32), (hi_mask << 32) | lo_mask)


def _next_value(
    model: int,
    masks: tuple[int, int],
    inc: int,
    we_lo: int | None,
    we_hi: int | None,
) -> tuple[int, int]:
    """Retorne o contador ideal depois de um clock e o o_wrap."""
    lo_mask, hi_mask = masks
    low, high = model & MASK32, model >> 32
    if we_hi is not None:
        high = we_hi & hi_mask
    if we_lo is not None:
        low = we_lo & lo_mask
    elif inc:
        if low == lo_mask:
            # Estoura quando a metade alta, se existe, está cheia.
            wrap = int(high == hi_mask)
            high = (high + 1) & hi_mask
            return high << 32, wrap
        low += 1
    return (high << 32) | low, 0


def _stimulus(
    prng: Prng, masks: tuple[int, int]
) -> tuple[int, int | None, int | None]:
    """Sorteie as entradas de um clock, que escreve só uma metade."""
    lo_mask, hi_mask = masks
    inc = prng.getrandbits(1)
    we_lo = prng.getrandbits(32) if prng.getrandbits(3) == 0 else None
    if we_lo is not None and prng.getrandbits(1):
        we_lo = prng.choice((lo_mask, lo_mask - 1, 0))
    we_hi = prng.getrandbits(32) if prng.getrandbits(4) == 0 else None
    # Sem forçar a metade alta cheia, larguras grandes nunca estouram.
    if we_hi is not None and prng.getrandbits(1):
        we_hi = hi_mask
    return inc, we_lo, (None if we_lo is not None else we_hi)


@cocotb.test()
async def test_random_traffic_matches_the_ideal_counter(dut: Dut) -> None:
    """Cheque tráfego aleatório contra o contador ideal da largura."""
    await start(dut)
    width, lo_mask, hi_mask = _masks(dut)
    masks = (lo_mask, hi_mask)
    prng = Prng(width + 7)
    model = 0
    wraps = 0
    for _ in range(3000):
        inc, we_lo, we_hi = _stimulus(prng, masks)
        model, wrap = _next_value(model, masks, inc, we_lo, we_hi)
        check_equal(await step(dut, inc, we_lo, we_hi), model, width)
        check_equal(int(dut.o_wrap.value), wrap, f"o_wrap, width {width}")
        wraps += wrap
    check_true(wraps > 0, "the random traffic never wrapped")
