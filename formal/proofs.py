"""Provas dos registradores, do synchronizer e do counter64."""

from pathlib import Path

from model import PROPS, SRC, Proof, Variant
from prover import Formal


def open_unit(name: str) -> tuple[Path, Path]:
    """Anuncia a unidade e devolve o VHDL e as propriedades dela."""
    print(name)
    return SRC / f"{name}.vhd", PROPS / f"{name}_props.sv"


def prove_synchronizer(formal: Formal) -> None:
    """Provas do synchronizer com duas e três etapas."""
    sync, props = open_unit("synchronizer")
    formal.netlist(
        sync, "synchronizer", "sync2", ("-gstages=2", "-gdata_width=2")
    )
    formal.check(
        "latency of two edges, zero after a reset, any input sequence"
        " (induction, 2 stages)",
        "PASS",
        Proof(
            "sync2.v",
            props,
            "prove",
            6,
            "-DSTAGES=2 -DWIDTH=2",
            "sync2_safety",
        ),
    )
    formal.check(
        "cover: a sample reaches the output and a reset empties the chain"
        " (2 stages)",
        "PASS",
        Proof(
            "sync2.v",
            props,
            "cover",
            12,
            "-DSTAGES=2 -DWIDTH=2 -DCOVER",
            "sync2_cover",
        ),
    )
    formal.netlist(
        sync, "synchronizer", "sync3", ("-gstages=3", "-gdata_width=1")
    )
    formal.check(
        "latency of three edges, zero after a reset, any input sequence"
        " (induction, 3 stages)",
        "PASS",
        Proof(
            "sync3.v",
            props,
            "prove",
            8,
            "-DSTAGES=3 -DWIDTH=1",
            "sync3_safety",
        ),
    )


def prove_flip_flop(formal: Formal) -> None:
    """Provas do flip_flop."""
    _, props = open_unit("flip_flop")
    formal.netlist(SRC / "flip_flop.vhd", "flip_flop", "ff")
    formal.check(
        "reset has priority, enable loads, no enable holds (induction)",
        "PASS",
        Proof("ff.v", props, "prove", 4, "", "ff_safety"),
    )
    formal.check(
        "cover: a load and a hold of a one are reachable",
        "PASS",
        Proof("ff.v", props, "cover", 10, "-DCOVER", "ff_cover"),
    )


def prove_generic_register(formal: Formal) -> None:
    """Provas do generic_register de 4 bits."""
    _, props = open_unit("generic_register")
    formal.netlist(
        SRC / "generic_register.vhd",
        "generic_register",
        "reg4",
        ("-gdata_width=4",),
    )
    formal.check(
        "reset has priority, enable loads, no enable holds (induction)",
        "PASS",
        Proof("reg4.v", props, "prove", 4, "-DWIDTH=4", "reg_safety"),
    )
    formal.check(
        "cover: a load and a hold of a non-zero value are reachable",
        "PASS",
        Proof("reg4.v", props, "cover", 10, "-DWIDTH=4 -DCOVER", "reg_cover"),
    )


def prove_clearable_register(formal: Formal) -> None:
    """Provas do clearable_register, com clear em zeros e em uns."""
    source, props = open_unit("clearable_register")
    formal.netlist(
        source,
        "clearable_register",
        "clr0",
        ("-gdata_width=4", "-gclear_value='0'"),
    )
    formal.check(
        "clear beats enable, enable loads, otherwise holds; clear to zeros"
        " (induction)",
        "PASS",
        Proof(
            "clr0.v",
            props,
            "prove",
            4,
            "-DWIDTH=4 -DCLEAR=1'b0",
            "clr0_safety",
        ),
    )
    formal.netlist(
        source,
        "clearable_register",
        "clr1",
        ("-gdata_width=4", "-gclear_value='1'"),
    )
    formal.check(
        "clear beats enable, enable loads, otherwise holds; clear to ones"
        " (induction)",
        "PASS",
        Proof(
            "clr1.v",
            props,
            "prove",
            4,
            "-DWIDTH=4 -DCLEAR=1'b1",
            "clr1_safety",
        ),
    )
    formal.check(
        "cover: a clear together with an enable and a plain load are"
        " reachable",
        "PASS",
        Proof(
            "clr0.v",
            props,
            "cover",
            10,
            "-DWIDTH=4 -DCLEAR=1'b0 -DCOVER",
            "clr0_cover",
        ),
    )


COUNTER64_PROOFS = (
    (
        "the value shown is the ideal 64-bit counter, carry and writes"
        " (induction)",
        "prove",
        4,
        "",
        "cnt_safety",
    ),
    (
        "monotonic without a write (induction)",
        "prove",
        4,
        "-DMONOTONIC",
        "cnt_monotonic",
    ),
    (
        "cover: the carry between the halves is reachable",
        "cover",
        12,
        "-DCOVER",
        "cnt_cover",
    ),
)


def prove_counter64(formal: Formal, cfg64: Path) -> None:
    """Provas do counter64 nas larguras de 32 e de 64 bits."""
    cnt, props = open_unit("counter64")
    formal.netlist(cnt, "counter64", "cnt")
    for label, mode, depth, defines, tag in COUNTER64_PROOFS:
        proof = Proof("cnt.v", props, mode, depth, defines, tag)
        formal.check(label, "PASS", proof)
    for width in (1, 20, 32, 33, 63):
        formal.netlist(cnt, "counter64", f"cnt{width}", (f"-gwidth={width}",))
        formal.check(
            f"width {width}: the value shown is the ideal counter of that"
            " width, writes truncated (induction)",
            "PASS",
            Proof(
                f"cnt{width}.v",
                props,
                "prove",
                4,
                f"-DWIDTH={width}",
                f"cnt{width}_safety",
            ),
        )
    # A mesma unidade com a palavra de 64 bits da configuração RV64
    # trocada na lista de fontes: a metade baixa guarda até 64 bits.
    for width in (1, 33, 64):
        name = f"cnt64_{width}"
        formal.netlist(
            cnt,
            "counter64",
            name,
            (f"-gwidth={width}",),
            variant=Variant(config=cfg64),
        )
        formal.check(
            f"RV64 word, width {width}: the value shown is the ideal"
            " counter of that width (induction)",
            "PASS",
            Proof(
                f"{name}.v",
                props,
                "prove",
                4,
                f"-DXLEN=64 -DWIDTH={width}",
                f"{name}_safety",
            ),
        )
    formal.netlist(
        cnt, "counter64", "cnt64_cov", variant=Variant(config=cfg64)
    )
    formal.check(
        "RV64 word, cover: the wrap of the 64-bit counter is reachable",
        "PASS",
        Proof(
            "cnt64_cov.v",
            props,
            "cover",
            12,
            "-DXLEN=64 -DCOVER",
            "cnt64_cover",
        ),
    )


def synthesize_mux_tree(formal: Formal) -> None:
    """Unidades sem prova que outros repositórios sintetizam."""
    files = (SRC / "utils_pkg.vhd", SRC / "mux_tree.vhd")
    print("mux_tree (synthesis only)")
    formal.synth_only(
        "mux_tree",
        "mux_tree_a",
        files,
        ("-gselector_width=2", "-gdata_width=4"),
    )
    formal.synth_only(
        "mux_tree",
        "mux_tree_b",
        files,
        ("-gselector_width=3", "-gdata_width=1"),
    )
