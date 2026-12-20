"""Caminhos, tipos e edições de texto da verificação formal."""

import re
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build/formal"
SRC = ROOT / "src"
PROPS = ROOT / "formal"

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
class Target:
    """O que um mutante altera e como a prova o vê."""

    source: Path
    props: Path
    entity: str
    defines: str = ""
    generics: tuple[str, ...] = ()
    depth: int = 8


@dataclass(frozen=True)
class Mutant:
    """Um defeito do VHDL que alguma prova precisa pegar."""

    target: Target
    name: str
    edits: tuple[Edit, ...]


def edit_line(line: str, edits: tuple[Edit, ...]) -> str:
    """Aplica cada substituição na primeira ocorrência da linha."""
    for pattern, replacement in edits:
        line = re.sub(pattern, lambda _m, r=replacement: r, line, count=1)
    return line


def apply_edits(text: str, edits: tuple[Edit, ...]) -> str:
    """Aplica as substituições linha a linha, como o sed."""
    lines = text.splitlines(keepends=True)
    return "".join(edit_line(line, edits) for line in lines)


def const_edit(name: str, kind: str, old: str, new: str) -> Edit:
    """Edição de uma constante ``name : kind := old;`` para ``new``."""
    pattern = rf"{name}\s*: {kind} := {old};"
    return pattern, f"{name} : {kind} := {new};"
