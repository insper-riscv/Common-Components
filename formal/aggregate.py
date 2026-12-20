#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.14"
# dependencies = []
# ///
"""Junta os resultados dos engines formais e decide cada prova.

Roda de qualquer pasta::

    uv run --script formal/aggregate.py <pasta dos result-<engine>.tsv>

Cada engine grava result-<engine>.tsv (veja formal/run.py): uma linha
por prova, com o id, o veredito esperado (pass ou fail), o veredito do
engine (pass, fail, error ou skip), o código de saída do sby, os
milissegundos e o rótulo. A última linha é ``end``, que só uma
execução que passou por todas as provas e mutantes grava. Um error (sem
veredito: tempo esgotado, queda) e um skip (prova que o engine não faz)
não são respostas. Para cada prova:

    nenhum engine respondeu                    -> FAIL (ninguém decidiu)
    um engine disse pass e outro fail          -> FAIL (os engines
                                                  discordam)
    os engines concordam e diferem do esperado -> FAIL
    caso contrário                             -> ok

A tabela de provas por engines vai para a saída padrão e, quando
definida, para $GITHUB_STEP_SUMMARY. O código de saída é 0 quando toda
prova está ok e 1 caso contrário. Também é 1 quando não há arquivo de
resultado, quando um arquivo não termina em ``end`` (o engine parou no
meio da execução), quando um engine tem mais de um arquivo ou quando
os engines registram vereditos esperados diferentes para a mesma
prova.
"""

import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

USAGE = "usage: aggregate.py <directory>"
ARGS_WITH_FOLDER = 2
# Última linha de um arquivo de execução completa (formal/run.py).
END_ROW = ["end"]
NO_ENGINE = "no engine answered"
DISAGREE = "the engines disagree"


class ResultError(Exception):
    """Arquivos de resultado que não se podem juntar."""


@dataclass
class Proof:
    """Uma prova e o que cada engine disse sobre ela."""

    wanted: str = ""
    verdicts: dict[str, str] = field(default_factory=dict[str, str])


@dataclass
class Table:
    """Provas na ordem em que aparecem e os engines com arquivo.

    ``incomplete`` guarda os engines cuja execução parou antes do fim.
    """

    engines: list[str] = field(default_factory=list[str])
    proofs: dict[str, Proof] = field(default_factory=dict[str, Proof])
    incomplete: list[str] = field(default_factory=list[str])


def engine_of(path: Path) -> str:
    """Retorne o engine, o nome entre ``result-`` e ``.tsv``."""
    name = re.sub(r"^.*result-", "", str(path))
    return re.sub(r"\.tsv$", "", name)


def result_files(folder: Path) -> list[Path]:
    """Encontre, em ordem, os result-*.tsv de uma pasta e subpastas."""
    found: list[Path] = []
    for root, _, names in os.walk(folder):
        found.extend(
            Path(root, name)
            for name in names
            if name.startswith("result-")
            and name.endswith(".tsv")
            and not Path(root, name).is_symlink()
        )
    return sorted(found, key=str)


def records(path: Path) -> list[list[str]]:
    """Leia as linhas de um arquivo de resultado, por tabulação."""
    lines = path.read_text(encoding="utf-8", errors="replace").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return [line.split("\t") for line in lines]


def field_of(row: list[str], number: int) -> str:
    """Retorne o campo de número ``number`` (de 1), vazio se faltar."""
    return row[number - 1] if len(row) >= number else ""


def record(table: Table, engine: str, row: list[str]) -> None:
    """Acrescente à tabela o que uma linha de resultado diz."""
    proof_id, wanted = field_of(row, 1), field_of(row, 2)
    proof = table.proofs.setdefault(proof_id, Proof(wanted))
    if proof.wanted != wanted:
        raise ResultError(
            f"proof {proof_id}: the engines record different wanted "
            f"verdicts ({proof.wanted} and {wanted})"
        )
    proof.verdicts[engine] = field_of(row, 3)


def load(files: list[Path]) -> Table:
    """Leia todos os arquivos de resultado numa só tabela."""
    table = Table()
    for path in files:
        engine = engine_of(path)
        if engine in table.engines:
            raise ResultError(f"engine {engine} has two result files")
        table.engines.append(engine)
        rows = records(path)
        if rows[-1:] == [END_ROW]:
            rows.pop()
        else:
            table.incomplete.append(engine)
        for row in rows:
            record(table, engine, row)
    return table


def judge(proof: Proof, engines: list[str]) -> tuple[list[str], str]:
    """Retorne o veredito de cada engine e o resultado da prova."""
    verdicts = [proof.verdicts.get(engine, "error") for engine in engines]
    passed = verdicts.count("pass")
    failed = verdicts.count("fail")
    if passed + failed == 0:
        result = f"FAIL: {NO_ENGINE}"
    elif passed > 0 and failed > 0:
        result = f"FAIL: {DISAGREE}"
    elif ("pass" if passed > 0 else "fail") != proof.wanted:
        result = f"FAIL: wanted {proof.wanted}"
    else:
        result = "ok"
    return verdicts, result


def render(table: Table) -> tuple[str, int]:
    """Monte a tabela de provas por engines e conte as que falham."""
    engines = table.engines
    out = "| proof |" + "".join(f" {engine} |" for engine in engines)
    out += " wanted | result |\n|:---|" + ":---:|" * len(engines)
    out += ":---:|:---|\n"
    failed = 0
    for proof_id, proof in table.proofs.items():
        verdicts, result = judge(proof, engines)
        failed += result != "ok"
        out += f"| {proof_id} |"
        out += "".join(f" {verdict} |" for verdict in verdicts)
        out += f" {proof.wanted} | {result} |\n"
    out += (
        f"\n{len(table.proofs)} proofs, {len(engines)} engines, "
        f"{failed} failed\n"
    )
    return out, failed


def write_summary(report: str) -> None:
    """Acrescente o relatório ao resumo do passo, se o CI o definiu."""
    summary = os.environ.get("GITHUB_STEP_SUMMARY", "")
    if summary:
        with Path(summary).open("a", encoding="utf-8") as handle:
            handle.write(f"### formal\n\n{report}")


def main(argv: list[str]) -> int:
    """Decida se as provas passam e devolva o código de saída."""
    if len(argv) < ARGS_WITH_FOLDER or not argv[1]:
        print(USAGE, file=sys.stderr)
        return 1
    folder = argv[1]
    files = result_files(Path(folder))
    if not files:
        print(
            f"formal: no result-<engine>.tsv in {folder}, so no engine ran",
            file=sys.stderr,
        )
        return 1
    try:
        table = load(files)
    except ResultError as error:
        print(f"formal: FAILED ({error})", file=sys.stderr)
        return 1
    report, failed = render(table)
    sys.stdout.write(report)
    write_summary(report)
    return conclude(table.incomplete, failed)


def conclude(incomplete: list[str], failed: int) -> int:
    """Diga por que o conjunto falhou, se falhou, e devolva o código."""
    for engine in incomplete:
        print(
            f"formal: FAILED (the result file of engine {engine} does not "
            "end with the end line, so its run stopped before the last proof)",
            file=sys.stderr,
        )
    if failed:
        print(
            "formal: FAILED (some proof has no answer, or the engines "
            "disagree, or they differ from the wanted verdict)",
            file=sys.stderr,
        )
    if failed or incomplete:
        return 1
    print("formal: every proof was decided and agrees with what is wanted")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
