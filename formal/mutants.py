"""Defeitos propositais do VHDL que as provas precisam pegar."""

from model import PROPS, SRC, Mutant, Target

ENABLE = r"if \(?i_enable = '1'\)? then"
RESET = r"if \(?i_rst = '1'\)? then"


def target(
    unit: str,
    defines: str = "",
    generics: tuple[str, ...] = (),
    depth: int = 8,
) -> Target:
    """Alvo de um defeito na própria unidade ``unit``."""
    return Target(
        SRC / f"{unit}.vhd",
        PROPS / f"{unit}_props.sv",
        unit,
        defines,
        generics,
        depth,
    )


SYNC = target(
    "synchronizer",
    "-DSTAGES=2 -DWIDTH=2",
    ("-gstages=2", "-gdata_width=2"),
)
FF = target("flip_flop", depth=6)
REG = target("generic_register", "-DWIDTH=4", ("-gdata_width=4",), 6)
CLR = target(
    "clearable_register",
    "-DWIDTH=4 -DCLEAR=1'b0",
    ("-gdata_width=4", "-gclear_value='0'"),
    6,
)
CLR_ONES = target(
    "clearable_register",
    "-DWIDTH=4 -DCLEAR=1'b1",
    ("-gdata_width=4", "-gclear_value='1'"),
    6,
)
CNT = target("counter64")
CNT20 = target("counter64", "-DWIDTH=20", ("-gwidth=20",))
CNT33 = target("counter64", "-DWIDTH=33", ("-gwidth=33",))
# O registrador das metades do counter64, provado pelo contador inteiro.
CNT_REG = Target(
    SRC / "generic_register.vhd", PROPS / "counter64_props.sv", "counter64"
)

MUTANTS: tuple[Mutant, ...] = (
    Mutant(
        SYNC,
        "sync_short_chain",
        ((r"o_d <= chain\(stages - 1\);", "o_d <= chain(stages - 2);"),),
    ),
    Mutant(
        SYNC,
        "sync_long_chain",
        (
            (r"array\(0 to stages - 1\)", "array(0 to stages)"),
            (r"1 to stages - 1 loop", "1 to stages loop"),
            (r"o_d <= chain\(stages - 1\);", "o_d <= chain(stages);"),
        ),
    ),
    Mutant(
        SYNC,
        "sync_reset_ignored",
        ((r"if i_rst = '1' then", "if false then"),),
    ),
    Mutant(
        SYNC,
        "sync_reset_stage0_only",
        (
            (
                r"chain <= \(others => \(others => '0'\)\);",
                "chain(0) <= (others => '0');",
            ),
        ),
    ),
    Mutant(
        FF,
        "ff_enable_ignored",
        ((ENABLE, "if true then"),),
    ),
    Mutant(
        FF,
        "ff_no_async_reset",
        ((RESET, "if (i_rst = '1' and rising_edge(i_clk)) then"),),
    ),
    Mutant(
        FF,
        "ff_reset_to_one",
        ((r"o_d <= '0';", "o_d <= '1';"),),
    ),
    Mutant(
        REG,
        "reg_enable_ignored",
        ((ENABLE, "if true then"),),
    ),
    Mutant(
        REG,
        "reg_reset_one_bit",
        ((r"o_d <= \(others => '0'\);", "o_d <= (0 => '1', others => '0');"),),
    ),
    Mutant(
        REG,
        "reg_no_hold",
        (
            (
                r"o_d <= i_d;",
                "o_d <= i_d; else o_d <= not o_d;",
            ),
        ),
    ),
    Mutant(
        CLR,
        "clr_enable_wins",
        (
            (
                r"load_data\s*<= \(others => clear_value\) when"
                r" i_clear = '1' else i_d;",
                "load_data <= i_d when i_enable = '1' else"
                " (others => clear_value);",
            ),
        ),
    ),
    Mutant(
        CLR,
        "clr_no_clear",
        (
            (
                r"load_enable\s*<= i_clear or i_enable;",
                "load_enable <= i_enable;",
            ),
        ),
    ),
    Mutant(
        CLR_ONES,
        "clr_wrong_value",
        ((r"\(others => clear_value\) when", "(others => '0') when"),),
    ),
    Mutant(
        CNT,
        "carry_lost",
        ((r"lo = LO_ALL_ONES", "lo(lo'high) = '1'"),),
    ),
    Mutant(
        CNT33,
        "width_one_bit_wider",
        (
            (
                r"HI_WIDTH\s*: natural\s*:= width - LO_WIDTH;",
                "HI_WIDTH : natural := width - LO_WIDTH + 1;",
            ),
        ),
    ),
    Mutant(
        CNT,
        "write_adds_one",
        (
            (
                r"lo_nxt <= i_wdata\(LO_WIDTH - 1 downto 0\) when",
                "lo_nxt <= std_logic_vector("
                "unsigned(i_wdata(LO_WIDTH - 1 downto 0)) + 1) when",
            ),
        ),
    ),
    Mutant(
        CNT,
        "no_increment_idle",
        ((r"lo_en\s*<= i_we_lo or i_inc;", "lo_en <= i_we_lo;"),),
    ),
    Mutant(
        CNT33,
        "wrap_without_hi",
        ((r"o_wrap\s*<= carry and hi_all_ones;", "o_wrap <= carry;"),),
    ),
    Mutant(
        CNT20,
        "wrap_on_lo_write",
        (
            (
                r"lo_wrap_nxt <= '1' when \(i_inc = '1' and i_we_lo = '0'"
                r" and",
                "lo_wrap_nxt <= '1' when (i_inc = '1' and",
            ),
        ),
    ),
    Mutant(
        CNT_REG,
        "cnt_sync_reset",
        ((RESET, "if (i_rst = '1' and rising_edge(i_clk)) then"),),
    ),
)
