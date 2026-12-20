"""Testes das faixas de generic: cada entidade recusa o valor inválido.

Cada caso elabora a própria entidade como topo, com o generic trocado
pela linha de comando do GHDL.
"""

import cocotb

from tests.python.unittests.checks import check_equal, check_true
from tests.python.unittests.dut import Dut
from tests.python.unittests.variants import simulate

UTILS = "src/utils_pkg.vhd"
TREE = (UTILS, "src/mux_tree.vhd")

# Entidade, fontes e o generic inválido com o texto do erro.
INVALID: tuple[tuple[str, tuple[str, ...], str, str], ...] = (
    *(
        (name, (f"src/{name}.vhd",), "data_width=0", f"{name}: data_width")
        for name in (
            "adder",
            "generic_register",
            "mux_2x1",
            "mux_4x1",
            "mux_8x1",
        )
    ),
    (
        "clearable_register",
        ("src/generic_register.vhd", "src/clearable_register.vhd"),
        "data_width=0",
        "data_width deve ser no mínimo 1",
    ),
    *(
        (
            name,
            (*TREE, f"src/{name}.vhd"),
            "data_width=0",
            "data_width deve ser no mínimo 1",
        )
        for name in ("mux_16x1", "mux_32x1", "mux_64x1")
    ),
    ("mux_tree", TREE, "data_width=0", "mux_tree: data_width"),
    ("mux_tree", TREE, "selector_width=0", "mux_tree: selector_width"),
    ("mux_tree", TREE, "selector_width=31", "not in range"),
    (
        "mux_tree_tb",
        (*TREE, "tests/vhdl/mux_tree_tb.vhd"),
        "selector_width=31",
        "not in range",
    ),
    (
        "synchronizer",
        ("src/synchronizer.vhd",),
        "stages=0",
        "stages deve ser no mínimo 2",
    ),
    (
        "synchronizer",
        ("src/synchronizer.vhd",),
        "stages=1",
        "stages deve ser no mínimo 2",
    ),
    (
        "synchronizer",
        ("src/synchronizer.vhd",),
        "data_width=0",
        "synchronizer: data_width",
    ),
)


@cocotb.test()
async def test_invalid_generics_fail(dut: Dut) -> None:
    """Falhe com a mensagem do generic para cada valor inválido."""
    del dut
    for top, sources, generic, message in INVALID:
        status, output = simulate(top, sources, (generic,))
        check_true(status != 0, f"{top} {generic} was accepted")
        check_true(message in output, f"{top} {generic}: {output}")


# Instância do flip_flop que não liga i_rst.
NO_RESET = """
library ieee;
use ieee.std_logic_1164.all;

entity reset_tb is
end entity reset_tb;

architecture rtl of reset_tb is
    signal clk : std_logic := '0';
    signal q   : std_logic;
begin
    inst_flip_flop : entity work.flip_flop
        port map (i_clk => clk, o_d => q{reset});
end architecture rtl;
"""


@cocotb.test()
async def test_flip_flop_reset_must_be_connected(dut: Dut) -> None:
    """Recuse a instância do flip_flop sem i_rst."""
    del dut
    sources = ("src/flip_flop.vhd",)
    connected = NO_RESET.format(reset=", i_rst => '0'")
    status, output = simulate("reset_tb", sources, text=connected)
    check_equal(status, 0, output)
    status, output = simulate(
        "reset_tb", sources, text=NO_RESET.format(reset="")
    )
    check_true(status != 0, "a flip_flop without i_rst was accepted")
    check_true("i_rst" in output, output)
