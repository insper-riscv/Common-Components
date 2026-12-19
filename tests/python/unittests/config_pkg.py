"""Teste do config_pkg: larguras, constantes derivadas e check_config.

A configuração padrão é lida da simulação do config_pkg_tb. As
configurações inválidas são cópias do pacote com uma constante
alterada, elaboradas com o GHDL; o check_config deve interromper cada
uma delas com uma falha de asserção.
"""

import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import cocotb
from cocotb.triggers import Timer

from tests.python.unittests.checks import check_equal, check_true
from tests.python.unittests.dut import Dut

ROOT = Path(__file__).resolve().parents[3]
SOURCES = ("src/utils_pkg.vhd", "src/config_pkg.vhd")
TESTBENCH = "tests/vhdl/config_pkg_tb.vhd"

# Larguras esperadas da configuração padrão (RV32I, endereço de 32b).
DEFAULT_WIDTHS = {
    "xlen": 32,
    "reg_bits": 5,
    "num_regs": 32,
    "addr_bits": 32,
    "word_len": 32,
    "reg_len": 5,
    "addr_len": 32,
    "map_len": 33,
}

# Configuração inválida por asserção do check_config, com a constante,
# o novo valor e o texto que a asserção deve reportar.
INVALID = (
    ("ISA_M", "true", "M exige Zmmul"),
    ("ISA_ZIHPM", "true", "Zicntr e Zihpm exigem Zicsr"),
    ("ISA_ZICNTR", "true", "Zicntr e Zihpm exigem Zicsr"),
    ("PRIV_M_INTERRUPTS", "true", "Interrupcoes exigem Zicsr"),
    ("ISA_SSCOFPMF", "true", "Sscofpmf exige Zihpm e interrupcoes"),
    ("PRIV_ACCESS_FAULTS", "true", "Falhas de acesso exigem Zicsr"),
    ("ADDR_BITS", "40", "ADDR_BITS maior que XLEN"),
    ("ADDR_BITS", "8", "resize_exact: o valor nao cabe em 9 bits"),
    ("ADDR_BITS", "24", "resize_exact: o valor nao cabe em 25 bits"),
    ("ADDR_BITS", "65", "ADDR_BITS maior que XLEN"),
    ("BOOT_MEMORY_BITS", "32", "BOOT_MEMORY_BITS deve ser menor"),
    ("INSTR_BASE", 'x"00000800"', "deve comecar depois da BOOT_MEMORY"),
    (
        "INSTR_END",
        'x"00001000"',
        "A memoria de instruções deve ter tamanho positivo",
    ),
    ("INSTR_END", 'x"00009000"', "deve terminar antes da memoria de dados"),
    (
        "DATA_END",
        'x"00008000"',
        "A memoria de dados deve ter tamanho positivo",
    ),
    ("MEM_L1I", "true", "exige MEM_INSTR_ON_BUS"),
    ("MEM_L1D", "true", "exige MEM_DATA_ON_BUS"),
    ("ISA_C", "true", "C exige Zca"),
    ("ISA_ZCLSD", "true", "Zclsd exige Zilsd e Zca"),
    ("ISA_SDEXT", "true", "Sdext exige Zicsr"),
    ("ISA_SMEPMP", "true", "ISA_SMEPMP exige PRIV_PMP_ENTRIES"),
    ("DBG_MODULE", "true", "DBG_MODULE exige ISA_SDEXT"),
    ("DBG_JTAG", "PINS", "exige DBG_MODULE"),
    ("DBG_TRIGGERS", "4", "DBG_TRIGGERS diferente de 0 exige ISA_SDTRIG"),
    ("DBG_TRIGGERS", "9", "DBG_TRIGGERS aceita"),
    ("DBG_TRACE_FORMAT", "NTRACE", "fora do padrao exige DBG_TRACE"),
    ("DBG_TRACE_SINK", "SMEM", "ainda nao aceita SMEM"),
    ("DBG_TRACE_RAM_KB", "3", "DBG_TRACE_RAM_KB aceita"),
)

# Trace ligado, base das combinações inválidas de mais de uma constante.
TRACE = (("DBG_TRACE", "true"),)
NTRACE = (*TRACE, ("DBG_TRACE_FORMAT", "NTRACE"))

# Trocas em conjunto que uma asserção deve barrar, com o texto dela.
INVALID_SETS = (
    (
        (
            ("RV64", "true"),
            ("ADDR_BITS", "57"),
            ("ISA_ZICSR", "true"),
            ("PRIV_PMP_ENTRIES", "16"),
        ),
        "acima do limite do PMP",
    ),
    ((("RV64", "true"), ("ISA_ZILSD", "true")), "ISA_ZILSD so existe"),
    (
        (("ISA_SDTRIG", "true"), ("ISA_ZICSR", "true")),
        "ISA_SDTRIG exige DBG_TRIGGERS",
    ),
    ((*TRACE, ("DBG_TRACE_RAM_KB", "0")), "destino RAM"),
    ((*TRACE, ("DBG_TRACE_SINK", "PIB")), "PIB exige"),
    ((*TRACE, ("DBG_TRACE_PIB_WIDTH", "8")), "MICTOR38"),
    ((*TRACE, ("DBG_TRACE_RETURN_MODE", "FULL")), "RETURN_STACK maior"),
    (
        (
            *NTRACE,
            ("DBG_TRACE_RETURN_MODE", "FULL"),
            ("DBG_TRACE_RETURN_STACK", "6"),
        ),
        "DBG_TRACE_RETURN_STACK ate 5",
    ),
    ((*NTRACE, ("DBG_TRACE_BPRED_BITS", "1")), "FORMAT ETRACE"),
    ((*NTRACE, ("DBG_TRACE_DATA", "true")), "DATA exige DBG_TRACE_FORMAT"),
    ((*TRACE, ("DBG_TRACE_NTRACE_MODE", "HTM")), "exige DBG_TRACE_FORMAT"),
)

# Depuração e trace ligados numa combinação que o check_config aceita.
DEBUG_AND_TRACE = (
    ("ISA_ZICSR", "true"),
    ("ISA_SDEXT", "true"),
    ("ISA_SDTRIG", "true"),
    ("DBG_MODULE", "true"),
    ("DBG_JTAG", "VIRTUAL"),
    ("DBG_TRIGGERS", "8"),
    *TRACE,
    ("DBG_TRACE_SINK", "PIB"),
    ("DBG_TRACE_PIB_WIDTH", "16"),
    ("DBG_TRACE_CONNECTOR", "MICTOR38"),
    ("DBG_TRACE_DATA", "true"),
)

# Todas as chaves booleanas, ligadas juntas numa configuração válida.
SWITCHES = (
    "RV64",
    "RVE",
    "MEM_L1I",
    "MEM_INSTR_ON_BUS",
    "MEM_DATA_ON_BUS",
    "MEM_L1D",
    "ISA_ZICCLSM",
    "ISA_ZIFENCEI",
    "ISA_ZIMOP",
    "ISA_ZICOND",
    "ISA_ZMMUL",
    "ISA_M",
    "ISA_ZICSR",
    "PRIV_M_INTERRUPTS",
    "PRIV_ACCESS_FAULTS",
    "ISA_ZICNTR",
    "ISA_ZIHPM",
    "ISA_SSCOFPMF",
    "ISA_ZIHINTNTL",
    "ISA_ZIHINTPAUSE",
    "ISA_ZTSO",
    "ISA_ZCA",
    "ISA_C",
    "ISA_SDEXT",
)


def _set_constant(text: str, name: str, value: str) -> str:
    """Retorne o texto com o valor inicial de uma constante trocado."""
    pattern = rf"(constant {name}\s*:\s*[^:]+?:= )([^;]*?)(;)"
    if name.endswith(("_END", "_BASE")) and name != "BOOT_MEMORY_BITS":
        pattern = rf"(constant {name}\s*:\s*map_addr_st := )([^;]*?)(;)"
        value = f"resize_exact(unsigned'({value}), ADDR_BITS + 1)"
    new, count = re.subn(pattern, rf"\g<1>{value}\g<3>", text, count=1)
    check_equal(count, 1, name)
    return new


def _elaborate(overrides: tuple[tuple[str, str], ...]) -> tuple[int, str]:
    """Elabore o testbench com as trocas e retorne o status."""
    ghdl = shutil.which("ghdl")
    check_true(ghdl is not None, "ghdl not found")
    text = (ROOT / SOURCES[1]).read_text(encoding="utf-8")
    for name, value in overrides:
        text = _set_constant(text, name, value)
    with tempfile.TemporaryDirectory() as work:
        variant = Path(work) / "config_pkg.vhd"
        variant.write_text(text, encoding="utf-8")
        files = [str(ROOT / SOURCES[0]), str(variant), str(ROOT / TESTBENCH)]
        base = [str(ghdl), "--std=08", f"--workdir={work}"]
        for command in (
            [*base[:1], "-a", *base[1:], *files],
            [*base[:1], "-e", *base[1:], "config_pkg_tb"],
            [*base[:1], "-r", *base[1:], "config_pkg_tb", "--stop-time=1ns"],
        ):
            done = subprocess.run(
                command, capture_output=True, text=True, check=False
            )
            if done.returncode != 0:
                return done.returncode, done.stdout + done.stderr
    return 0, ""


@cocotb.test()
async def test_default_widths(dut: Dut) -> None:
    """Cheque XLEN, REG_BITS, NUM_REGS, ADDR_BITS e os subtipos."""
    await Timer(1, unit="ns")
    for name, expected in DEFAULT_WIDTHS.items():
        check_equal(int(getattr(dut, f"o_{name}").value), expected, name)
    check_equal(int(dut.o_rv64.value), 0)
    check_equal(int(dut.o_rve.value), 0)
    check_equal(int(dut.o_isa_ok.value), 1)


@cocotb.test()
async def test_default_relations(dut: Dut) -> None:
    """Cheque XLEN, NUM_REGS e REG_BITS contra RV64 e RVE."""
    await Timer(1, unit="ns")
    xlen = int(dut.o_xlen.value)
    check_equal(xlen, 64 if int(dut.o_rv64.value) else 32)
    reg_bits = int(dut.o_reg_bits.value)
    check_equal(reg_bits, 4 if int(dut.o_rve.value) else 5)
    check_equal(int(dut.o_num_regs.value), 2**reg_bits)
    check_equal(int(dut.o_word_len.value), xlen)
    check_equal(int(dut.o_map_len.value), int(dut.o_addr_bits.value) + 1)


@cocotb.test()
async def test_default_composites_and_map(dut: Dut) -> None:
    """Cheque as constantes compostas e o mapa de memória padrão."""
    await Timer(1, unit="ns")
    check_equal(int(dut.o_cap_counters.value), 0)
    expected = {
        "boot_end": 0x1000,
        "instr_base": 0x1000,
        "instr_end": 0x8000,
        "data_base": 0x8000,
        "data_end": 0x40000000,
    }
    for name, value in expected.items():
        check_equal(int(getattr(dut, f"o_{name}").value), value, name)


@cocotb.test()
async def test_isa_string(dut: Dut) -> None:
    """Cheque o nome da ISA padrão."""
    await Timer(1, unit="ns")
    raw = int(dut.o_isa.value).to_bytes(16, "big")
    check_equal(raw.decode("ascii").strip(), "rv32i_zicclsm")


@cocotb.test()
async def test_valid_variant_elaborates(dut: Dut) -> None:
    """Cheque que uma configuração RV64 válida passa no check_config."""
    del dut
    status, output = _elaborate((("RV64", "true"), ("ADDR_BITS", "40")))
    check_equal(status, 0, output)


# Mapa compacto, que cabe em um espaço de endereços de 14 bits.
COMPACT = (
    ("ADDR_BITS", "14"),
    ("BOOT_MEMORY_BITS", "10"),
    ("INSTR_BASE", 'x"0400"'),
    ("INSTR_END", 'x"1000"'),
    ("DATA_BASE", 'x"1000"'),
    ("DATA_END", 'x"4000"'),
)


@cocotb.test()
async def test_compact_map_below_16_bits(dut: Dut) -> None:
    """Cheque que um mapa compacto elabora com menos de 16 bits."""
    del dut
    status, output = _elaborate(COMPACT)
    check_equal(status, 0, output)
    status, output = _elaborate((*COMPACT, ("ADDR_BITS", "13")))
    check_true(status != 0, "a map above ADDR_BITS was accepted")
    check_true("resize_exact" in output, output)


@cocotb.test()
async def test_invalid_configurations_fail(dut: Dut) -> None:
    """Cheque que o check_config barra cada configuração inválida."""
    del dut
    for name, value, message in INVALID:
        status, output = _elaborate(((name, value),))
        check_true(status != 0, f"{name}={value} was accepted")
        check_true(message in output, f"{name}={value}: {output}")


@cocotb.test()
async def test_invalid_combinations_fail(dut: Dut) -> None:
    """Cheque que o check_config barra cada combinação inválida."""
    del dut
    for overrides, message in INVALID_SETS:
        status, output = _elaborate(overrides)
        check_true(status != 0, f"{overrides} was accepted")
        check_true(message in output, f"{overrides}: {output}")


@cocotb.test()
async def test_debug_and_trace_elaborate(dut: Dut) -> None:
    """Cheque que depuração e trace juntos passam no check_config."""
    del dut
    status, output = _elaborate(DEBUG_AND_TRACE)
    check_equal(status, 0, output)


@cocotb.test()
async def test_m_with_zmmul_elaborates(dut: Dut) -> None:
    """Cheque que Zmmul elabora sozinha e junto com M."""
    del dut
    for overrides in (
        (("ISA_ZMMUL", "true"),),
        (("ISA_M", "true"), ("ISA_ZMMUL", "true")),
    ):
        status, output = _elaborate(overrides)
        check_equal(status, 0, output)


@cocotb.test()
async def test_every_switch_on_elaborates(dut: Dut) -> None:
    """Cheque que o pacote elabora com todas as chaves ligadas."""
    del dut
    status, output = _elaborate(tuple((name, "true") for name in SWITCHES))
    check_equal(status, 0, output)


@cocotb.test()
async def test_cache_rules_accept_buses(dut: Dut) -> None:
    """Cheque que cada cache elabora com sua memória no barramento."""
    del dut
    for overrides in (
        (("MEM_L1I", "true"), ("MEM_INSTR_ON_BUS", "true")),
        (("MEM_L1D", "true"), ("MEM_DATA_ON_BUS", "true")),
        (
            ("MEM_L1I", "true"),
            ("MEM_INSTR_ON_BUS", "true"),
            ("MEM_L1D", "true"),
            ("MEM_DATA_ON_BUS", "true"),
        ),
        (("MEM_INSTR_ON_BUS", "true"), ("MEM_DATA_ON_BUS", "true")),
    ):
        status, output = _elaborate(overrides)
        check_equal(status, 0, output)


# Trocas que declaram um perfil RISC-V que a configuração não cumpre,
# com o texto que a asserção deve reportar.
INVALID_PROFILES = (
    (("ISA_PROFILE", '"RVI20U32"'), ("RVE", "true"), "exige a base I"),
    (("ISA_PROFILE", '"RVI20U32"'), ("RV64", "true"), "exige XLEN 32"),
    (("ISA_PROFILE", '"RVA23U64"'), ("RVE", "false"), "desconhecido"),
)

# O que os perfis obrigam, sobre a configuração padrão (com Zicclsm).
RVI20U32 = tuple(
    (name, "true")
    for name in (
        "ISA_M",
        "ISA_ZMMUL",
        "ISA_ZCA",
        "ISA_ZICSR",
        "ISA_ZICNTR",
        "ISA_ZIHPM",
        "ISA_ZIFENCEI",
        "ISA_ZTSO",
    )
)
MC100 = (
    *RVI20U32,
    ("PRIV_M_INTERRUPTS", "true"),
    ("PRIV_ACCESS_FAULTS", "true"),
    ("PRIV_PMP_ENTRIES", "16"),
)
MC200 = (
    *MC100,
    *(
        (name, "true")
        for name in (
            "ISA_ZBA",
            "ISA_ZBB",
            "ISA_ZBS",
            "ISA_ZCB",
            "ISA_ZCMP",
            "ISA_ZCMT",
            "ISA_U",
        )
    ),
)
PROFILES = (("RVI20U32", RVI20U32), ("MC100-32", MC100), ("MC200-32", MC200))


@cocotb.test()
async def test_riscv_profile(dut: Dut) -> None:
    """Cheque que o perfil declarado é aceito ou recusado pelo nome."""
    del dut
    for name, needed in PROFILES:
        chosen = ("ISA_PROFILE", f'"{name}"')
        status, output = _elaborate((chosen, *needed))
        check_equal(status, 0, output)
        status, output = _elaborate((chosen, *needed[:-1]))
        check_true(status != 0, f"{name} without {needed[-1][0]} accepted")
        check_true(f"{name} exige" in output, output)
    for profile, change, message in INVALID_PROFILES:
        status, output = _elaborate((profile, change))
        check_true(status != 0, f"{profile[1]} with {change} was accepted")
        check_true(message in output, f"{change}: {output}")
