"""Execução das ferramentas e registro dos vereditos das provas.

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

from model import (
    OUT,
    ROOT,
    SRC,
    Edit,
    FormalError,
    Mutant,
    Outcome,
    Proof,
    Variant,
    apply_edits,
)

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
# Quartus e não tem lógica, então a cópia analisada aqui é sem ele. O
# comando vai até o primeiro ";" fora de uma string.
QUARTUS_ATTRIBUTE = re.compile(
    r'^[ \t]*attribute[ \t]+altera_attribute\b(?:"[^"\n]*"|[^";])*;[^\n]*\n?',
    re.MULTILINE,
)


def strip_quartus_attribute(text: str) -> str:
    """Remove as declarações e especificações do atributo da Quartus."""
    return QUARTUS_ATTRIBUTE.sub("", text)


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


def close_results(results: Path, warnings: list[str]) -> None:
    """Fecha com "end" o resultado de uma execução sem avisos.

    Um aviso não muda o veredito de linha alguma, então só a falta do
    "end" leva o formal/aggregate.py a recusar o arquivo.
    """
    if warnings:
        return
    with results.open("a", encoding="utf-8") as handle:
        handle.write("end\n")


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

        A síntese deve parar com uma falha de asserção do check_config.
        Isso é o resultado desejado e vale um veredito FAIL (como um
        mutante pego); uma configuração que o GHDL aceita vale PASS, que
        quem chama rejeita. Uma parada por outro motivo (erro de
        sintaxe, queda do GHDL) não é veredito e vale ERROR.
        """
        tag = f"rej_{label}"
        log = OUT / f"{tag}.ghdl.log"
        sink = io.StringIO()
        with contextlib.redirect_stderr(sink):
            try:
                self.netlist(
                    SRC / "config_pkg.vhd",
                    "config_pkg_tb",
                    tag,
                    variant=Variant(config=config),
                )
            except FormalError as error:
                if "assertion failure" in log.read_text(encoding="utf-8"):
                    return Outcome("FAIL")
                note = f"GHDL stopped without an assertion failure: {error}"
                return Outcome("ERROR", "-", 0, note)
        return Outcome("PASS")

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
        target = mutant.target
        original = target.source.read_text(encoding="utf-8")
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
            target.entity,
            tag,
            target.generics,
            variant=Variant(replaces=target.source),
        )
        proof = Proof(
            f"{tag}.v",
            target.props,
            "bmc",
            target.depth,
            target.defines,
            tag,
        )
        self.check(f"mutant {mutant.name} is caught", "FAIL", proof)
