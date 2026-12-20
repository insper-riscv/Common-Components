"""Teste dos pacotes de trace: RHTI, fluxo e registradores.

O trace_pkg_tb confere as codificações contra as normas na
configuração padrão. As larguras que dependem do config_pkg são
conferidas em cópias dele elaboradas com o GHDL.
"""

import cocotb
from cocotb.triggers import Timer

from tests.python.unittests.checks import check_equal, check_true
from tests.python.unittests.dut import Dut
from tests.python.unittests.variants import elaborate

TESTBENCH = "tests/vhdl/trace_pkg_tb.vhd"
PACKAGES = (
    "src/rhti_pkg.vhd",
    "src/trace_stream_pkg.vhd",
    "src/trace_control_pkg.vhd",
)

# Trocas no config_pkg e os generics com o que elas devem derivar.
VARIANTS = (
    ((("ISA_ZCA", "true"),), ("exp_iaddr_lsb=1",)),
    ((("RV64", "true"),), ("exp_xlen=64",)),
    (
        (("DBG_TRACE", "true"), ("DBG_TRACE_DATA", "true")),
        ("exp_type_width=1",),
    ),
    (
        (
            ("RV64", "true"),
            ("ISA_ZCA", "true"),
            ("DBG_TRACE", "true"),
            ("DBG_TRACE_DATA", "true"),
        ),
        ("exp_xlen=64", "exp_iaddr_lsb=1", "exp_type_width=1"),
    ),
)


@cocotb.test()
async def test_encodings_match_specifications(dut: Dut) -> None:
    """Cheque as codificações na configuração padrão."""
    await Timer(1, unit="ns")
    check_equal(int(dut.o_ok.value), 1)


@cocotb.test()
async def test_widths_follow_configuration(dut: Dut) -> None:
    """Cheque as larguras derivadas em cada variante."""
    del dut
    for overrides, generics in VARIANTS:
        status, output = elaborate(overrides, TESTBENCH, PACKAGES, generics)
        check_equal(status, 0, output)


@cocotb.test()
async def test_wrong_expectation_fails(dut: Dut) -> None:
    """Cheque que uma largura diferente interrompe o testbench."""
    del dut
    status, output = elaborate((), TESTBENCH, PACKAGES, ("exp_xlen=64",))
    check_true(status != 0, "a wrong width was accepted")
    check_true("larguras derivadas" in output, output)
