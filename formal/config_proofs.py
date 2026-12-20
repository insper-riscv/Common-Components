"""Provas do config_pkg e rejeição das configurações inválidas."""

from pathlib import Path

from model import Edit, Proof, Variant, const_edit
from proofs import open_unit
from prover import Formal

INVALID_CONFIGS: tuple[tuple[str, str, str, tuple[Edit, ...]], ...] = (
    (
        "m_no_zmmul",
        "invalid: M without Zmmul is rejected by check_config",
        "bad_m",
        (const_edit("ISA_M", "boolean", "false", "true"),),
    ),
    (
        "zihpm_no_zicsr",
        "invalid: Zihpm without Zicsr is rejected by check_config",
        "bad_zihpm",
        (const_edit("ISA_ZIHPM", "boolean", "false", "true"),),
    ),
    (
        "irq_no_zicsr",
        "invalid: interrupts without Zicsr are rejected by check_config",
        "bad_irq",
        (const_edit("PRIV_M_INTERRUPTS", "boolean", "false", "true"),),
    ),
    (
        "sscof_no_zihpm",
        "invalid: Sscofpmf without Zihpm is rejected by check_config",
        "bad_sscof",
        (const_edit("ISA_SSCOFPMF", "boolean", "false", "true"),),
    ),
    (
        "af_no_zicsr",
        "invalid: access faults without Zicsr are rejected by check_config",
        "bad_af",
        (const_edit("PRIV_ACCESS_FAULTS", "boolean", "false", "true"),),
    ),
    (
        "addr40_rv32",
        "invalid: a 40-bit address without RV64 is rejected by check_config",
        "bad_addr40",
        (const_edit("constant ADDR_BITS", "natural", "XLEN", "40"),),
    ),
    (
        "addr8",
        "invalid: an 8-bit address does not hold the default map",
        "bad_addr8",
        (const_edit("constant ADDR_BITS", "natural", "XLEN", "8"),),
    ),
    (
        "data_empty",
        "invalid: an empty data memory is rejected by check_config",
        "bad_data",
        (
            (
                r"DATA_END\s*: map_addr_st := "
                r"resize_exact\(unsigned'\(x\"40000000\"\)",
                "DATA_END : map_addr_st := "
                'resize_exact(unsigned\'(x"00008000")',
            ),
        ),
    ),
)


def map_edit(name: str, old: str, new: str) -> Edit:
    """Edição de uma base ou de um fim do mapa de um literal a outro."""
    declared = f"{name} : map_addr_st := resize_exact(unsigned'("
    pattern = (
        rf"{name}\s*: map_addr_st := resize_exact\(unsigned'\(x\"{old}\"\)"
    )
    return pattern, f'{declared}x"{new}")'


# Mapa compacto em um espaço de endereços de 14 bits.
COMPACT_EDITS = (
    const_edit("constant ADDR_BITS", "natural", "XLEN", "14"),
    (
        r"BOOT_MEMORY_BITS\s*: natural\s*:= 12;",
        "BOOT_MEMORY_BITS : natural := 10;",
    ),
    map_edit("INSTR_BASE", "00001000", "0400"),
    map_edit("INSTR_END", "00008000", "1000"),
    map_edit("DATA_BASE", "00008000", "1000"),
    map_edit("DATA_END", "40000000", "4000"),
)


def prove_compact_config_pkg(
    formal: Formal, source: Path, props: Path
) -> None:
    """Provas do config_pkg com o endereço físico de 14 bits."""
    compact = formal.config_variant("addr14", COMPACT_EDITS)
    formal.netlist(
        source, "config_pkg_tb", "cfg_addr14", variant=Variant(config=compact)
    )
    formal.check(
        "ADDR_BITS = 14 with a compact map swapped into the source list:"
        " widths, subtypes and map (induction)",
        "PASS",
        Proof(
            "cfg_addr14.v",
            props,
            "prove",
            2,
            "-DADDR=14",
            "cfg_addr14_safety",
        ),
    )


def prove_config_pkg(formal: Formal) -> Path:
    """Provas do config_pkg e rejeição das configurações inválidas.

    Devolve a configuração RV64 com endereço de 40 bits, que o counter64
    reaproveita.
    """
    source, props = open_unit("config_pkg")
    formal.netlist(source, "config_pkg_tb", "cfg_default")
    formal.check(
        "default configuration (RV32I, 32-bit address): widths, subtypes,"
        " map and ISA name (induction)",
        "PASS",
        Proof("cfg_default.v", props, "prove", 2, "", "cfg_default_safety"),
    )
    cfg64 = formal.config_variant(
        "rv64_addr40",
        (
            const_edit("constant RV64", "boolean", "false", "true"),
            const_edit("constant ADDR_BITS", "natural", "XLEN", "40"),
        ),
    )
    formal.netlist(
        source, "config_pkg_tb", "cfg_rv64", variant=Variant(config=cfg64)
    )
    formal.check(
        "RV64 = true, ADDR_BITS = 40 swapped into the source list: widths,"
        " subtypes, map and ISA name (induction)",
        "PASS",
        Proof(
            "cfg_rv64.v",
            props,
            "prove",
            2,
            "-DRV64=1 -DADDR=40",
            "cfg_rv64_safety",
        ),
    )
    cfge = formal.config_variant(
        "rv32e", (const_edit("constant RVE", "boolean", "false", "true"),)
    )
    formal.netlist(
        source, "config_pkg_tb", "cfg_rv32e", variant=Variant(config=cfge)
    )
    formal.check(
        "RVE = true swapped into the source list: 16 registers of 4 bits"
        " (induction)",
        "PASS",
        Proof("cfg_rv32e.v", props, "prove", 2, "-DRVE=1", "cfg_rv32e_safety"),
    )
    prove_compact_config_pkg(formal, source, props)
    for tag, label, variant, edits in INVALID_CONFIGS:
        config = formal.config_variant(variant, edits)
        formal.expect(label, "FAIL", f"rej_{tag}", formal.reject(tag, config))
    return cfg64
