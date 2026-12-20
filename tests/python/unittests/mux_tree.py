"""Teste do mux_tree (via mux_tree_tb) para qualquer stage_bits.

A palavra selecionada por i_sel = n deve ser a palavra n.
"""

import cocotb
from cocotb.triggers import Timer

from tests.python.unittests.checks import check_equal
from tests.python.unittests.dut import Dut


def make_words(count: int, width: int) -> list[int]:
    """Retorne count palavras da largura dada, distintas se couberem.

    O passo 37 é ímpar, então i * 37 + 11 é uma bijeção módulo
    qualquer potência de dois. Com 2**width >= count nenhuma palavra
    se repete, e um caminho errado pela árvore não passa despercebido.

    Parameters
    ----------
    count : int
        Quantidade de palavras.
    width : int
        Largura de cada palavra.

    Returns
    -------
    list of int
        As palavras, na ordem do seletor.
    """
    mask = (1 << width) - 1
    return [(i * 37 + 11) & mask for i in range(count)]


@cocotb.test()
async def test_selects_each_word(dut: Dut) -> None:
    """Varra todo o seletor e passe cada palavra em sequência."""
    width = len(dut.o_d)
    words = make_words(1 << len(dut.i_sel), width)
    dut.i_flat.value = sum(w << (width * i) for i, w in enumerate(words))
    for sel, expected in enumerate(words):
        dut.i_sel.value = sel
        await Timer(1, unit="ns")
        check_equal(int(dut.o_d.value), expected, sel)


@cocotb.test()
async def test_follows_data_change(dut: Dut) -> None:
    """Mude as palavras com seletor fixo e acompanhe a saída."""
    width = len(dut.o_d)
    count = 1 << len(dut.i_sel)
    mask = (1 << width) - 1
    for sel in (0, count - 1, count // 2):
        dut.i_sel.value = sel
        for offset in (5, 91):
            words = [(w + offset) & mask for w in make_words(count, width)]
            dut.i_flat.value = sum(
                w << (width * i) for i, w in enumerate(words)
            )
            await Timer(1, unit="ns")
            check_equal(int(dut.o_d.value), words[sel], (sel, offset))
