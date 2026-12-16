#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.14"
# dependencies = []
# ///
"""Verificação formal do Common-Components com o SymbiYosys.

Cobre o synchronizer, os três registradores, o config_pkg e o counter64.
Precisa de ghdl, yosys, sby e do engine escolhido por FORMAL_ENGINE,
todos presentes na imagem ci-vhdl. Roda da raiz do repositório::

    FORMAL_ENGINE=bitwuzla uv run formal/run.py

FORMAL_ENGINE vale yices, bitwuzla (o padrão) ou abc-bmc3. Os dois
primeiros são solvers SMT do engine smtbmc; o abc-bmc3 é o verificador
de modelos limitado do ABC, que não tem indução nem cover e por isso
pula essas provas. FORMAL_TIMEOUT (segundos, 900 por padrão) limita
cada prova.

Além do relatório, a execução grava build/formal/result-<engine>.tsv,
com uma linha por prova e as colunas id, esperado (pass ou fail),
veredito (pass, fail, error ou skip), código de saída do sby,
milissegundos e rótulo. O formal/aggregate.py junta esses arquivos
entre os engines.

Um aviso é um erro. Toda saída do ghdl e do sby ou yosys (provas e
mutantes) passa por ``Formal.scan_warnings``; qualquer linha com a
palavra "warning" faz a execução falhar, com o arquivo e a linha. As
opções que escondem avisos (-Wno-*) não são usadas: a causa do aviso se
corrige no VHDL ou nas provas.
"""

import contextlib
import io
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build/formal"
SRC = ROOT / "src"
PROPS = ROOT / "formal"
SBY_FAIL = 2
SBY_ERROR = 16
SBY_TIMEOUT = 124
ENGINES = ("yices", "bitwuzla", "abc-bmc3")
LABEL_WIDTH = 62

# O ABC imprime "Warning:" sobre o arquivo AIGER que o SymbiYosys
# entrega a ele (a entrada de clock é consumida pelo passo clk2ff, e o
# ABC conta quantas saídas lê como restrições, ou avisa que não há
# nenhuma). Elas descrevem o formato de arquivo da ferramenta, não o
# projeto nem as provas, e não dá para removê-las do projeto. Só valem
# para o abc-bmc3.
ABC_NOTES = re.compile(
    r"(aig: Warning: Treating undriven bit props\.\\clk like \$anyseq\."
    r"|aig: Warning: Treating a total of 1 undriven bits in props like"
    r" \$anyseq\."
    r"|engine_0: Warning: (The last (output is|[0-9]+ outputs are)"
    r" interpreted as (a )?constraints?\."
    r"|The network has no constraints\.))$"
)
WARNING_WORD = re.compile(
    r"(^|[^A-Za-z0-9_])warnings?([^A-Za-z0-9_]|$)", re.IGNORECASE
)
WARNING_SUMMARY = re.compile(
    r"warnings?: 0 (unique )?(messages|total)", re.IGNORECASE
)
# Unidades em ordem de análise; o mutante ocupa o lugar da original.
ANALYSIS_ORDER = (
    SRC / "utils_pkg.vhd",
    SRC / "config_pkg.vhd",
    SRC / "flip_flop.vhd",
    SRC / "generic_register.vhd",
    SRC / "synchronizer.vhd",
    SRC / "clearable_register.vhd",
    SRC / "counter64.vhd",
    ROOT / "tests/vhdl/config_pkg_tb.vhd",
)
# O atributo da Quartus do synchronizer (altera_attribute) é
# desconhecido do GHDL, que avisa sobre ele. Só anota o sinal para a
# Quartus e não tem lógica, então a cópia analisada aqui é sem ele.
QUARTUS_ATTRIBUTE_START = "attribute altera_attribute"
QUARTUS_ATTRIBUTE_END = '";'

Edit = tuple[str, str]


class FormalError(Exception):
    """Falha que interrompe a execução inteira."""


@dataclass(frozen=True)
class Variant:
    """Troca na lista de fontes: um mutante ou outro config_pkg."""

    replaces: Path | None = None
    config: Path | None = None


@dataclass(frozen=True)
class Proof:
    """Uma chamada ao sby: netlist, propriedades, modo e opções."""

    netlist: str
    props: Path
    mode: str
    depth: int
    defines: str
    tag: str


@dataclass(frozen=True)
class Outcome:
    """Resultado de uma prova, como o ``expect`` o registra."""

    verdict: str
    rc: str = "0"
    ms: int = 0
    note: str = ""


@dataclass(frozen=True)
class Mutant:
    """Um defeito do VHDL que alguma prova precisa pegar."""

    source: Path
    props: Path
    entity: str
    defines: str
    name: str
    edits: tuple[Edit, ...]
    generics: tuple[str, ...] = ()
    depth: int = 8


def edit_line(line: str, edits: tuple[Edit, ...]) -> str:
    """Aplica cada substituição na primeira ocorrência da linha."""
    for pattern, replacement in edits:
        line = re.sub(pattern, lambda _m, r=replacement: r, line, count=1)
    return line


def apply_edits(text: str, edits: tuple[Edit, ...]) -> str:
    """Aplica as substituições linha a linha, como o sed."""
    lines = text.splitlines(keepends=True)
    return "".join(edit_line(line, edits) for line in lines)


def strip_quartus_attribute(text: str) -> str:
    """Remove o atributo da Quartus, até a linha que termina em ";."""
    kept: list[str] = []
    skipping = False
    for line in text.splitlines(keepends=True):
        if not skipping and QUARTUS_ATTRIBUTE_START in line:
            skipping = True
            continue
        if skipping:
            skipping = not line.rstrip("\n").endswith(QUARTUS_ATTRIBUTE_END)
            continue
        kept.append(line)
    return "".join(kept)


def leave_virtualenv() -> None:
    """Tira o ambiente do `uv run` do PATH das ferramentas externas.

    O sby e o yosys usam o `python3` do sistema, com as dependências
    deles; o `python3` do ambiente temporário do uv não as tem.
    """
    if sys.prefix == sys.base_prefix:
        return
    venv_bin = str(Path(sys.prefix) / "bin")
    entries = os.environ.get("PATH", "").split(os.pathsep)
    kept = [entry for entry in entries if entry != venv_bin]
    os.environ["PATH"] = os.pathsep.join(kept)
    os.environ.pop("VIRTUAL_ENV", None)


def tool(name: str) -> str:
    """Resolve o caminho de uma ferramenta externa no PATH."""
    path = shutil.which(name)
    if path is None:
        raise FormalError(f"{name} not found in PATH")
    return path


def run_tool(command: list[str], log: Path, stdout: Path | None = None) -> int:
    """Roda um comando em build/formal e acrescenta o stderr ao log."""
    with log.open("a", encoding="utf-8") as err:
        if stdout is None:
            return subprocess.run(
                command, cwd=OUT, stderr=err, check=False
            ).returncode
        with stdout.open("w", encoding="utf-8") as out:
            return subprocess.run(
                command, cwd=OUT, stdout=out, stderr=err, check=False
            ).returncode


@dataclass
class Formal:
    """Estado de uma execução: engine, resultados, avisos e falha."""

    engine: str
    timeout_s: int
    fail: bool = False
    warnings: list[str] = field(default_factory=list[str])

    @property
    def results(self) -> Path:
        """Arquivo de resultados deste engine."""
        return OUT / f"result-{self.engine}.tsv"

    def scan_warnings(self, log: Path) -> None:
        """Registra e imprime as linhas de ``log`` com "warning".

        A palavra vale inteira ou no plural, sem diferenciar
        maiúsculas (ghdl ":warning:", yosys "Warning:", sby
        "warning"). Um nome como warning_count não casa, porque o
        sublinhado faz parte da palavra, e o resumo "Warnings: 0 unique
        messages, 0 total" do yosys é ignorado. A única exceção são as
        notas do ABC, só no abc-bmc3 e só nos logs do sby, que não são
        os do ghdl.
        """
        ignore_abc = (
            self.engine == "abc-bmc3"
            and log.suffix == ".log"
            and not log.name.endswith(".ghdl.log")
        )
        text = log.read_text(encoding="utf-8", errors="replace")
        for number, line in enumerate(text.splitlines(), start=1):
            if not WARNING_WORD.search(line):
                continue
            numbered = f"{number}:{line}"
            if WARNING_SUMMARY.search(numbered):
                continue
            if ignore_abc and ABC_NOTES.search(numbered):
                continue
            message = (
                f"formal: WARNING treated as error: "
                f"{log.relative_to(ROOT)}:{numbered}"
            )
            self.warnings.append(message)
            print(message, file=sys.stderr)

    def expect(
        self, label: str, wanted: str, tag: str, outcome: Outcome
    ) -> None:
        """Compara o resultado com o esperado e o grava no TSV.

        Um ERROR (a ferramenta não chegou a um veredito) nunca casa,
        nem com um FAIL esperado; um SKIP é uma prova que este engine
        não faz e não é falha.
        """
        row = (
            tag,
            wanted.lower(),
            outcome.verdict.lower(),
            outcome.rc,
            str(outcome.ms),
            label,
        )
        with self.results.open("a", encoding="utf-8") as handle:
            handle.write("\t".join(row) + "\n")
        shown = f"{label:<{LABEL_WIDTH}}"
        if outcome.verdict == "SKIP":
            print(f"  skip  {shown} {outcome.note}")
        elif outcome.verdict == "ERROR":
            print(f"  ERROR {shown} {outcome.note}")
            self.fail = True
        elif outcome.verdict == wanted:
            print(f"  ok    {shown} {wanted} ({outcome.ms} ms)")
        else:
            print(f"  WRONG {shown} wanted {wanted}, got {outcome.verdict}")
            self.fail = True

    def netlist(
        self,
        vhdl: Path,
        entity: str,
        name: str,
        generics: tuple[str, ...] = (),
        variant: Variant | None = None,
    ) -> None:
        """Sintetiza no GHDL a netlist Verilog de ``entity``.

        O mutante ocupa o lugar da unidade original na ordem de
        análise: ``variant.replaces`` nomeia o arquivo que ele
        substitui, e ``vhdl`` é analisado no lugar dele.
        ``variant.config`` troca o config_pkg.
        """
        work, log = self._workspace(name)
        variant = variant or Variant()
        replaces = variant.replaces or vhdl
        order = (variant.config or ANALYSIS_ORDER[1],)
        files = (ANALYSIS_ORDER[0], *order, *ANALYSIS_ORDER[2:])
        for original in files:
            source = vhdl if original == replaces else original
            copy = work / source.name
            copy.write_text(
                strip_quartus_attribute(source.read_text(encoding="utf-8")),
                encoding="utf-8",
            )
            self._analyze(work, log, copy)
        self._synthesize(work, log, name, entity, generics)

    @staticmethod
    def _workspace(name: str) -> tuple[Path, Path]:
        """Cria a pasta de trabalho e o log vazio de uma síntese."""
        work = OUT / f"work_{name}"
        log = OUT / f"{name}.ghdl.log"
        work.mkdir(parents=True, exist_ok=True)
        log.write_text("", encoding="utf-8")
        return work, log

    def _analyze(self, work: Path, log: Path, file: Path) -> None:
        """Analisa um arquivo VHDL no GHDL."""
        command = [tool("ghdl"), "-a", "--std=08", f"--workdir={work}"]
        self._must(run_tool([*command, str(file)], log), log)

    def _synthesize(
        self,
        work: Path,
        log: Path,
        name: str,
        entity: str,
        generics: tuple[str, ...],
    ) -> None:
        """Sintetiza ``entity`` em Verilog e confere os avisos."""
        command = [tool("ghdl"), "--synth", "--std=08"]
        command += [f"--workdir={work}", "--out=verilog", *generics, entity]
        self._must(run_tool(command, log, OUT / f"{name}.v"), log)
        self.scan_warnings(log)

    @staticmethod
    def _must(rc: int, log: Path) -> None:
        """Interrompe a execução, com o log, se ``rc`` não for zero."""
        if rc != 0:
            print(log.read_text(encoding="utf-8"), file=sys.stderr)
            raise FormalError(f"command failed, see {log}")

    @staticmethod
    def config_variant(name: str, edits: tuple[Edit, ...]) -> Path:
        """Cópia do config_pkg.vhd com as constantes trocadas.

        É o arquivo que ``variant.config`` põe no lugar do padrão na
        lista de fontes, a mesma troca que o formal do Core faz. O
        gerador do Tools escreve o mesmo pacote, com o mesmo nome de
        unidade, para uma plataforma.
        """
        original = (SRC / "config_pkg.vhd").read_text(encoding="utf-8")
        edited = apply_edits(original, edits)
        if edited == original:
            raise FormalError(f"config {name}: the edit did not change it")
        copy = OUT / f"config_{name}.vhd"
        copy.write_text(edited, encoding="utf-8")
        return copy

    def reject(self, label: str, config: Path) -> Outcome:
        """Confere que o GHDL recusa a configuração inválida.

        A síntese precisa parar com uma falha de asserção do check_config.
        Isso é o resultado desejado e vale um veredito FAIL (como um
        mutante pego); uma configuração que o GHDL aceita vale PASS, que
        quem chama rejeita.
        """
        tag = f"rej_{label}"
        log = OUT / f"{tag}.ghdl.log"
        stopped = False
        sink = io.StringIO()
        with contextlib.redirect_stderr(sink):
            try:
                self.netlist(
                    SRC / "config_pkg.vhd",
                    "config_pkg_tb",
                    tag,
                    variant=Variant(config=config),
                )
            except FormalError:
                stopped = "assertion failure" in log.read_text(
                    encoding="utf-8"
                )
        return Outcome("FAIL" if stopped else "PASS")

    def prove(self, proof: Proof) -> Outcome:
        """Roda o sby e devolve PASS, FAIL, SKIP ou ERROR.

        PASS é o código 0 do sby, FAIL é o 2 (um contraexemplo ou um
        objetivo que não se cobre) e qualquer outro (4 desconhecido, 8
        tempo esgotado, 16 erro, 124 o FORMAL_TIMEOUT) é ERROR: a
        ferramenta não chegou a um veredito. O abc-bmc3 só verifica
        propriedades limitadas de projetos com registradores, então
        responde SKIP para indução, cover e projeto combinacional.
        """
        if self.engine == "abc-bmc3" and proof.mode != "bmc":
            note = f"abc-bmc3 has no {proof.mode}"
            return Outcome("SKIP", "-", 0, note)
        (OUT / f"{proof.tag}.sby").write_text(
            self._sby_file(proof), encoding="utf-8"
        )
        log = OUT / f"{proof.tag}.log"
        began = time.monotonic_ns()
        rc = self._run_sby(proof, log)
        ended = time.monotonic_ns()
        self.scan_warnings(log)
        combinational = "Does not work for combinational networks"
        if (
            self.engine == "abc-bmc3"
            and rc == SBY_ERROR
            and combinational in log.read_text(encoding="utf-8")
        ):
            note = "abc-bmc3 does not work for a combinational design"
            return Outcome("SKIP", str(rc), 0, note)
        ms = (ended - began) // 1_000_000
        if rc == 0:
            return Outcome("PASS", str(rc), ms)
        if rc == SBY_FAIL:
            return Outcome("FAIL", str(rc), ms)
        note = f"sby exited with code {rc}, not a verdict (see {log.name})"
        return Outcome("ERROR", str(rc), ms, note)

    def _sby_file(self, proof: Proof) -> str:
        """Texto do arquivo .sby da prova."""
        if self.engine == "abc-bmc3":
            engine_line = "abc bmc3"
            options = "aigsmt none"
            script = "techmap\nopt -fast\nsetundef -anyseq"
        else:
            engine_line = f"smtbmc {self.engine}"
            options = script = ""
        props = proof.props
        return (
            f"[options]\nmode {proof.mode}\ndepth {proof.depth}\n"
            f"{options}\n[engines]\n{engine_line}\n[script]\n"
            f"read_verilog -formal -sv {proof.defines} "
            f"{proof.netlist} {props}\nprep -top props\n{script}\n"
            f"[files]\n{proof.netlist}\n{props}\n"
        )

    def _run_sby(self, proof: Proof, log: Path) -> int:
        """Roda o sby com o tempo limite; 124 quando ele estoura."""
        command = [tool("sby"), "-f", f"{proof.tag}.sby"]
        with log.open("w", encoding="utf-8") as handle:
            try:
                return subprocess.run(
                    command,
                    cwd=OUT,
                    stdout=handle,
                    stderr=subprocess.STDOUT,
                    timeout=self.timeout_s,
                    check=False,
                ).returncode
            except subprocess.TimeoutExpired:
                return SBY_TIMEOUT

    def check(self, label: str, wanted: str, proof: Proof) -> None:
        """Prova e registra o resultado esperado."""
        self.expect(label, wanted, proof.tag, self.prove(proof))

    def synth_only(
        self,
        entity: str,
        name: str,
        files: tuple[Path, ...],
        generics: tuple[str, ...],
    ) -> None:
        """Sintetiza uma unidade sem prova, que não pode dar aviso."""
        work, log = self._workspace(name)
        for file in files:
            self._analyze(work, log, file)
        self._synthesize(work, log, name, entity, generics)
        shown = f"{entity} {' '.join(generics)}"
        print(f"  ok    {shown:<{LABEL_WIDTH}} synthesized")

    def mutant(self, mutant: Mutant) -> None:
        """Aplica o defeito numa cópia e exige que a prova falhe."""
        original = mutant.source.read_text(encoding="utf-8")
        edited = apply_edits(original, mutant.edits)
        if edited == original:
            raise FormalError(
                f"mutant {mutant.name}: the edit did not change the file"
            )
        copy = OUT / f"mut_{mutant.name}.vhd"
        copy.write_text(edited, encoding="utf-8")
        tag = f"mut_{mutant.name}"
        self.netlist(
            copy,
            mutant.entity,
            tag,
            mutant.generics,
            variant=Variant(replaces=mutant.source),
        )
        proof = Proof(
            f"{tag}.v", mutant.props, "bmc", mutant.depth, mutant.defines, tag
        )
        self.check(f"mutant {mutant.name} is caught", "FAIL", proof)


def const_edit(name: str, kind: str, old: str, new: str) -> Edit:
    """Edição de uma constante ``name : kind := old;`` para ``new``."""
    pattern = rf"{name}\s*: {kind} := {old};"
    return pattern, f"{name} : {kind} := {new};"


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


ENABLE = r"if \(?i_enable = '1'\)? then"
RESET = r"if \(?i_rst = '1'\)? then"
SYNC = SRC / "synchronizer.vhd"
SYNC_PROPS = PROPS / "synchronizer_props.sv"
SYNC_DEFINES = "-DSTAGES=2 -DWIDTH=2"
SYNC_GENERICS = ("-gstages=2", "-gdata_width=2")
FF = SRC / "flip_flop.vhd"
FF_PROPS = PROPS / "flip_flop_props.sv"
REG = SRC / "generic_register.vhd"
REG_PROPS = PROPS / "generic_register_props.sv"
CLR = SRC / "clearable_register.vhd"
CLR_PROPS = PROPS / "clearable_register_props.sv"
CNT = SRC / "counter64.vhd"
CNT_PROPS = PROPS / "counter64_props.sv"
CLR_GENERICS = ("-gdata_width=4", "-gclear_value='0'")

MUTANTS: tuple[Mutant, ...] = (
    Mutant(
        SYNC,
        SYNC_PROPS,
        "synchronizer",
        SYNC_DEFINES,
        "sync_short_chain",
        ((r"o_d <= chain\(stages - 1\);", "o_d <= chain(stages - 2);"),),
        SYNC_GENERICS,
    ),
    Mutant(
        SYNC,
        SYNC_PROPS,
        "synchronizer",
        SYNC_DEFINES,
        "sync_long_chain",
        ((r"o_d <= chain\(stages - 1\);", "o_d <= chain(0);"),),
        SYNC_GENERICS,
    ),
    Mutant(
        SYNC,
        SYNC_PROPS,
        "synchronizer",
        SYNC_DEFINES,
        "sync_reset_ignored",
        ((r"if i_rst = '1' then", "if false then"),),
        SYNC_GENERICS,
    ),
    Mutant(
        SYNC,
        SYNC_PROPS,
        "synchronizer",
        SYNC_DEFINES,
        "sync_reset_stage0_only",
        (
            (
                r"chain <= \(others => \(others => '0'\)\);",
                "chain(0) <= (others => '0');",
            ),
        ),
        SYNC_GENERICS,
    ),
    Mutant(
        FF,
        FF_PROPS,
        "flip_flop",
        "",
        "ff_enable_ignored",
        ((ENABLE, "if true then"),),
        (),
        6,
    ),
    Mutant(
        FF,
        FF_PROPS,
        "flip_flop",
        "",
        "ff_no_async_reset",
        ((RESET, "if (i_rst = '1' and rising_edge(i_clk)) then"),),
        (),
        6,
    ),
    Mutant(
        FF,
        FF_PROPS,
        "flip_flop",
        "",
        "ff_reset_to_one",
        ((r"o_d <= '0';", "o_d <= '1';"),),
        (),
        6,
    ),
    Mutant(
        REG,
        REG_PROPS,
        "generic_register",
        "-DWIDTH=4",
        "reg_enable_ignored",
        ((ENABLE, "if true then"),),
        ("-gdata_width=4",),
        6,
    ),
    Mutant(
        REG,
        REG_PROPS,
        "generic_register",
        "-DWIDTH=4",
        "reg_reset_one_bit",
        ((r"o_d <= \(others => '0'\);", "o_d <= (0 => '1', others => '0');"),),
        ("-gdata_width=4",),
        6,
    ),
    Mutant(
        REG,
        REG_PROPS,
        "generic_register",
        "-DWIDTH=4",
        "reg_no_hold",
        ((r"o_d <= i_d;", "o_d <= not i_d;"),),
        ("-gdata_width=4",),
        6,
    ),
    Mutant(
        CLR,
        CLR_PROPS,
        "clearable_register",
        "-DWIDTH=4 -DCLEAR=1'b0",
        "clr_enable_wins",
        (
            (
                r"load_data\s*<= \(others => clear_value\) when"
                r" i_clear = '1' else i_d;",
                "load_data <= i_d when i_enable = '1' else"
                " (others => clear_value);",
            ),
        ),
        CLR_GENERICS,
        6,
    ),
    Mutant(
        CLR,
        CLR_PROPS,
        "clearable_register",
        "-DWIDTH=4 -DCLEAR=1'b0",
        "clr_no_clear",
        (
            (
                r"load_enable\s*<= i_clear or i_enable;",
                "load_enable <= i_enable;",
            ),
        ),
        CLR_GENERICS,
        6,
    ),
    Mutant(
        CLR,
        CLR_PROPS,
        "clearable_register",
        "-DWIDTH=4 -DCLEAR=1'b1",
        "clr_wrong_value",
        ((r"\(others => clear_value\) when", "(others => '0') when"),),
        ("-gdata_width=4", "-gclear_value='1'"),
        6,
    ),
    Mutant(
        CNT,
        CNT_PROPS,
        "counter64",
        "",
        "carry_lost",
        ((r"lo = LO_ALL_ONES", "lo(lo'high) = '1'"),),
    ),
    Mutant(
        CNT,
        CNT_PROPS,
        "counter64",
        "-DWIDTH=33",
        "width_one_bit_wider",
        (
            (
                r"HI_WIDTH\s*: natural\s*:= width - LO_WIDTH;",
                "HI_WIDTH : natural := width - LO_WIDTH + 1;",
            ),
        ),
        ("-gwidth=33",),
    ),
    Mutant(
        CNT,
        CNT_PROPS,
        "counter64",
        "",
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
        CNT_PROPS,
        "counter64",
        "",
        "no_increment_idle",
        ((r"lo_en\s*<= i_we_lo or i_inc;", "lo_en <= i_we_lo;"),),
    ),
    Mutant(
        CNT,
        CNT_PROPS,
        "counter64",
        "-DWIDTH=33",
        "wrap_without_hi",
        ((r"o_wrap\s*<= carry and hi_all_ones;", "o_wrap <= carry;"),),
        ("-gwidth=33",),
    ),
    Mutant(
        CNT,
        CNT_PROPS,
        "counter64",
        "-DWIDTH=20",
        "wrap_on_lo_write",
        (
            (
                r"lo_wrap_nxt <= '1' when \(i_inc = '1' and i_we_lo = '0'"
                r" and",
                "lo_wrap_nxt <= '1' when (i_inc = '1' and",
            ),
        ),
        ("-gwidth=20",),
    ),
)


def read_engine() -> str:
    """Lê FORMAL_ENGINE e recusa um valor desconhecido."""
    engine = os.environ.get("FORMAL_ENGINE", "bitwuzla")
    if engine not in ENGINES:
        print(
            "FORMAL_ENGINE must be yices, bitwuzla or abc-bmc3,"
            f" not '{engine}'",
            file=sys.stderr,
        )
        sys.exit(2)
    return engine


def run(formal: Formal) -> None:
    """Roda todas as provas e os mutantes."""
    prove_synchronizer(formal)
    prove_flip_flop(formal)
    prove_generic_register(formal)
    prove_clearable_register(formal)
    cfg64 = prove_config_pkg(formal)
    prove_counter64(formal, cfg64)
    synthesize_mux_tree(formal)
    for mutant in MUTANTS:
        formal.mutant(mutant)


def main() -> None:
    """Prepara build/formal, roda tudo e sai com 1 se algo falhou."""
    leave_virtualenv()
    engine = read_engine()
    timeout_s = int(os.environ.get("FORMAL_TIMEOUT", "900"))
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    formal = Formal(engine, timeout_s)
    formal.results.write_text("", encoding="utf-8")
    try:
        run(formal)
    except FormalError as error:
        print(f"formal: {error}", file=sys.stderr)
        sys.exit(1)
    if formal.warnings:
        print(
            f"formal: {len(formal.warnings)} warning(s) found; a warning"
            " is an error (see above)"
        )
        formal.fail = True
    if formal.fail:
        print("formal: FAILED (logs in build/formal)")
        sys.exit(1)
    print("formal: all expectations met")


if __name__ == "__main__":
    main()
