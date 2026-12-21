"""Teste do config_pkg: larguras, constantes derivadas e check_config.

A configuração padrão é lida da simulação do config_pkg_tb. As
configurações inválidas são cópias do pacote com uma constante
alterada, elaboradas com o GHDL; o check_config deve interromper cada
uma delas com uma falha de asserção.
"""

import cocotb
from cocotb.triggers import Timer

from tests.python.unittests.checks import check_equal, check_true
from tests.python.unittests.dut import Dut
from tests.python.unittests.variants import elaborate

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
    ("MEM_L1I_WINDOW_BITS", "25", "MEM_L1I_WINDOW_BITS aceita"),
    ("MEM_L1I_WINDOW_BITS", "30", "MEM_L1I_WINDOW_BITS aceita"),
    ("MEM_L1D_WINDOW_BITS", "25", "MEM_L1D_WINDOW_BITS aceita"),
    ("MEM_L1D_WINDOW_BITS", "30", "MEM_L1D_WINDOW_BITS aceita"),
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
    ("DBG_TRACE_CONTEXT_BITS", "16", "DBG_TRACE_CONTEXT_BITS aceita"),
    ("DBG_TRACE_CONTEXT_BITS", "32", "fora do padrao exige DBG_TRACE"),
    ("ISA_B", "true", "B exige Zba, Zbb e Zbs"),
    ("ISA_ZBC", "true", "Zbc exige Zbkc"),
    ("ISA_ZCB", "true", "Zcb, Zcmp, Zcmt e Zcmop exigem Zca"),
    ("ISA_ZCMP", "true", "Zcb, Zcmp, Zcmt e Zcmop exigem Zca"),
    ("ISA_ZCMT", "true", "Zcb, Zcmp, Zcmt e Zcmop exigem Zca"),
    ("ISA_ZCMOP", "true", "Zcb, Zcmp, Zcmt e Zcmop exigem Zca"),
    ("ISA_ZCE", "true", "Zce exige Zca, Zcb, Zcmp e Zcmt"),
    ("ISA_U", "true", "Modo U exige Zicsr"),
    ("ISA_SMRNMI", "true", "Smrnmi exige Zicsr"),
    ("ISA_SDTRIG", "true", "Sdtrig exige Zicsr"),
    ("MUL_RADIX", "3", "MUL_RADIX aceita"),
    ("MUL_RADIX", "4", "MUL_RADIX 4 exige MUL_IMPL"),
    ("MUL_STAGES", "5", "MUL_STAGES aceita"),
    ("MUL_STAGES", "3", "MUL_STAGES diferente de 2 exige MUL_IMPL"),
    ("DIV_RADIX", "3", "DIV_RADIX aceita"),
    ("PRIV_PMP_ENTRIES", "32", "PRIV_PMP_ENTRIES aceita"),
    ("PRIV_PMP_ENTRIES", "16", "diferente de 0 exige ISA_ZICSR"),
    ("DBG_TRACE_RETURN_STACK", "8", "DBG_TRACE_RETURN_STACK aceita"),
    ("DBG_TRACE_BPRED_BITS", "8", "DBG_TRACE_BPRED_BITS aceita"),
    ("DBG_TRACE_JTC_BITS", "8", "DBG_TRACE_JTC_BITS aceita"),
    ("DBG_TRACE_TIME_BITS", "8", "DBG_TRACE_TIME_BITS aceita"),
    ("DBG_TRACE_PIB_WIDTH", "3", "DBG_TRACE_PIB_WIDTH aceita"),
    *(
        # O fim de linha separa da mensagem "exige DBG_TRACE_FORMAT".
        (name, value, f"{name} fora do padrao exige DBG_TRACE\n")
        for name, value in (
            ("DBG_TRACE_SINK", "PIB"),
            ("DBG_TRACE_RAM_KB", "8"),
            ("DBG_TRACE_RETURN_MODE", "FULL"),
            ("DBG_TRACE_RETURN_STACK", "1"),
            ("DBG_TRACE_BPRED_BITS", "1"),
            ("DBG_TRACE_JTC_BITS", "1"),
            ("DBG_TRACE_TIME_BITS", "16"),
            ("DBG_TRACE_DATA", "true"),
            ("DBG_TRACE_PIB_WIDTH", "1"),
            ("DBG_TRACE_NTRACE_MODE", "HTM"),
            ("DBG_TRACE_CONNECTOR", "MIPI20"),
        )
    ),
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
    ((*TRACE, ("DBG_TRACE_PIB_WIDTH", "8")), "MICTOR38"),
    ((*TRACE, ("DBG_TRACE_RETURN_MODE", "FULL")), "RETURN_STACK maior"),
    ((*TRACE, ("DBG_TRACE_RETURN_STACK", "1")), "RETURN_MODE diferente"),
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
    (
        (*NTRACE, ("DBG_TRACE_CONTEXT_BITS", "32")),
        "CONTEXT_BITS diferente de 0 exige",
    ),
    ((*TRACE, ("DBG_TRACE_NTRACE_MODE", "HTM")), "exige DBG_TRACE_FORMAT"),
    ((*NTRACE, ("DBG_TRACE_JTC_BITS", "1")), "JTC_BITS diferente de 0 exige"),
    ((("ISA_ZCA", "true"), ("ISA_ZCMT", "true")), "Zcmt exige Zicsr"),
    # O Zclsd exige o Zilsd, cuja asserção de RV64 dispara primeiro.
    (
        (
            ("RV64", "true"),
            ("ISA_ZCA", "true"),
            ("ISA_ZILSD", "true"),
            ("ISA_ZCLSD", "true"),
        ),
        "so existe em RV32",
    ),
)

# Trace em combinações que o check_config aceita.
VALID_TRACE_SETS = (
    TRACE,
    (*TRACE, ("DBG_TRACE_SINK", "ATB")),
    (*TRACE, ("DBG_TRACE_SINK", "PIB"), ("DBG_TRACE_PIB_WIDTH", "0")),
    (*NTRACE, ("DBG_TRACE_NTRACE_MODE", "HTM")),
    (*NTRACE, ("DBG_TRACE_NTRACE_MODE", "BTM")),
    (
        *TRACE,
        ("DBG_TRACE_RETURN_MODE", "FULL"),
        ("DBG_TRACE_RETURN_STACK", "7"),
        ("DBG_TRACE_BPRED_BITS", "7"),
        ("DBG_TRACE_JTC_BITS", "7"),
        ("DBG_TRACE_TIME_BITS", "48"),
    ),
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
    ("DBG_TRACE_CONTEXT_BITS", "32"),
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
    "ISA_B",
    "ISA_ZBA",
    "ISA_ZBB",
    "ISA_ZBS",
    "ISA_ZBC",
    "ISA_ZBKB",
    "ISA_ZBKC",
    "ISA_ZBKX",
    "ISA_ZCB",
    "ISA_ZCMP",
    "ISA_ZCMT",
    "ISA_ZCMOP",
    "ISA_ZCE",
    "ISA_U",
    "ISA_SMRNMI",
)


@cocotb.test()
async def test_default_widths(dut: Dut) -> None:
    """Cheque XLEN, REG_BITS, NUM_REGS, ADDR_BITS e os subtipos."""
    await Timer(1, unit="ns")
    for name, expected in DEFAULT_WIDTHS.items():
        check_equal(int(dut[f"o_{name}"].value), expected, name)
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
        check_equal(int(dut[f"o_{name}"].value), value, name)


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
    status, output = elaborate((("RV64", "true"), ("ADDR_BITS", "40")))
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
    status, output = elaborate(COMPACT)
    check_equal(status, 0, output)
    status, output = elaborate((*COMPACT, ("ADDR_BITS", "13")))
    check_true(status != 0, "a map above ADDR_BITS was accepted")
    check_true("resize_exact" in output, output)


@cocotb.test()
async def test_invalid_configurations_fail(dut: Dut) -> None:
    """Cheque que o check_config barra cada configuração inválida."""
    del dut
    for name, value, message in INVALID:
        status, output = elaborate(((name, value),))
        check_true(status != 0, f"{name}={value} was accepted")
        check_true(message in output, f"{name}={value}: {output}")


@cocotb.test()
async def test_invalid_combinations_fail(dut: Dut) -> None:
    """Cheque que o check_config barra cada combinação inválida."""
    del dut
    for overrides, message in INVALID_SETS:
        status, output = elaborate(overrides)
        check_true(status != 0, f"{overrides} was accepted")
        check_true(message in output, f"{overrides}: {output}")


@cocotb.test()
async def test_debug_and_trace_elaborate(dut: Dut) -> None:
    """Cheque que depuração e trace juntos passam no check_config."""
    del dut
    status, output = elaborate(DEBUG_AND_TRACE)
    check_equal(status, 0, output)


@cocotb.test()
async def test_trace_options_elaborate(dut: Dut) -> None:
    """Cheque cada formato e destino de trace aceito."""
    del dut
    for overrides in VALID_TRACE_SETS:
        status, output = elaborate(overrides)
        check_equal(status, 0, f"{overrides}: {output}")


@cocotb.test()
async def test_m_with_zmmul_elaborates(dut: Dut) -> None:
    """Cheque que Zmmul elabora sozinha e junto com M."""
    del dut
    for overrides in (
        (("ISA_ZMMUL", "true"),),
        (("ISA_M", "true"), ("ISA_ZMMUL", "true")),
    ):
        status, output = elaborate(overrides)
        check_equal(status, 0, output)


@cocotb.test()
async def test_every_switch_on_elaborates(dut: Dut) -> None:
    """Cheque que o pacote elabora com todas as chaves ligadas."""
    del dut
    status, output = elaborate(tuple((name, "true") for name in SWITCHES))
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
        status, output = elaborate(overrides)
        check_equal(status, 0, output)


# Trocas que declaram um perfil RISC-V que a configuração não cumpre,
# com o texto que a asserção deve reportar.
INVALID_PROFILES = (
    (("ISA_PROFILE", '"RVI20U32"'), ("RVE", "true"), "exige a base I"),
    (("ISA_PROFILE", '"RVI20U32"'), ("RV64", "true"), "exige XLEN 32"),
    (("ISA_PROFILE", '"RVA23U64"'), ("RVE", "false"), "desconhecido"),
)

# O RVI20U32 não obriga nenhuma extensão (RISC-V Profiles, seção
# 4.1.2): M, C, Zifencei, Zicntr e Zihpm são opcionais, então a base
# I pura o cumpre.
RVI20U32: tuple[tuple[str, str], ...] = ()
# O que o MC100-32 obriga, sobre a configuração padrão (com Zicclsm).
MC_BASE = tuple(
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
    *MC_BASE,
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
        status, output = elaborate((chosen, *needed))
        check_equal(status, 0, output)
        if not needed:
            continue
        status, output = elaborate((chosen, *needed[:-1]))
        check_true(status != 0, f"{name} without {needed[-1][0]} accepted")
        check_true(f"{name} exige" in output, output)
    for profile, change, message in INVALID_PROFILES:
        status, output = elaborate((profile, change))
        check_true(status != 0, f"{profile[1]} with {change} was accepted")
        check_true(message in output, f"{change}: {output}")


@cocotb.test()
async def test_cache_window_follows_a_narrow_address(dut: Dut) -> None:
    """Aceite a janela igual a ADDR_BITS só abaixo de 26 bits."""
    del dut
    narrow = (
        ("MEM_L1I_WINDOW_BITS", "14"),
        ("MEM_L1D_WINDOW_BITS", "14"),
    )
    status, output = elaborate((*COMPACT, *narrow))
    check_equal(status, 0, output)
    status, output = elaborate((*COMPACT, ("MEM_L1I_WINDOW_BITS", "13")))
    check_true(status != 0, "a window other than ADDR_BITS was accepted")
    check_true("MEM_L1I_WINDOW_BITS aceita" in output, output)
