#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.14"
# dependencies = []
# ///
"""Testes do formal/aggregate.py sobre resultados inventados.

Cada caso escreve arquivos result-<engine>.tsv numa pasta temporária e
confere o código de saída do agregador. Roda da raiz do repositório::

    uv run --script formal/check_aggregate.py
"""

import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from prover import close_results

AGGREGATE = Path(__file__).resolve().parent / "aggregate.py"


def row(proof: str, wanted: str, verdict: str) -> str:
    """Retorne uma linha de arquivo de resultado, por tabulação."""
    return f"{proof}\t{wanted}\t{verdict}\t0\t10\tlabel of {proof}\n"


@dataclass
class Suite:
    """Pasta de trabalho e contagem de casos que falharam."""

    work: Path
    failures: int = 0

    def case(
        self,
        name: str,
        wanted: int,
        results: dict[str, list[tuple[str, str, str]]],
        truncated: tuple[str, ...] = (),
    ) -> None:
        """Escreva os resultados do caso, rode o agregador e confira.

        A chave de ``results`` é o engine, com uma subpasta opcional à
        frente (``a/yices``). O arquivo de uma chave em ``truncated``
        fica sem a linha "end", como o de uma execução interrompida.
        """
        folder = self.work / name
        folder.mkdir()
        for key, rows in results.items():
            *parents, engine = key.split("/")
            target = folder.joinpath(*parents)
            target.mkdir(exist_ok=True)
            text = "".join(row(*each) for each in rows)
            if key not in truncated:
                text += "end\n"
            (target / f"result-{engine}.tsv").write_text(
                text, encoding="utf-8"
            )
        self.decide(name, wanted, folder)

    def warned(self, name: str, wanted: int, warnings: list[str]) -> None:
        """Feche um resultado como o run.py faz e rode o agregador.

        Todas as provas do arquivo dão o esperado; ``warnings`` são os
        avisos da execução.
        """
        folder = self.work / name
        folder.mkdir()
        results = folder / "result-yices.tsv"
        results.write_text(row("p1", "pass", "pass"), encoding="utf-8")
        close_results(results, warnings)
        self.decide(name, wanted, folder)

    def decide(self, name: str, wanted: int, folder: Path) -> None:
        """Rode o agregador na pasta e confira o código de saída."""
        done = subprocess.run(
            [sys.executable, str(AGGREGATE), str(folder)],
            capture_output=True,
            text=True,
            check=False,
        )
        if done.returncode == wanted:
            print(f"ok    {name}")
            return
        print(f"WRONG {name}: exit {done.returncode}, wanted {wanted}")
        print(done.stdout + done.stderr, end="")
        self.failures += 1


def run_cases(suite: Suite) -> None:
    """Rode todos os casos de agregação entre engines."""
    safe = ("p1", "pass", "pass")
    caught = ("m1", "fail", "fail")
    suite.case(
        "every engine agrees with what is wanted",
        0,
        {"yices": [safe, caught], "bitwuzla": [safe, caught]},
    )
    suite.case(
        "an engine with an error does not stop another from deciding",
        0,
        {
            "bitwuzla": [safe, caught],
            "yices": [("p1", "pass", "error"), ("m1", "fail", "error")],
        },
    )
    suite.case(
        "a skip is not an answer, and the other engine decides",
        0,
        {
            "bitwuzla": [safe, ("c1", "pass", "pass")],
            "abc-bmc3": [safe, ("c1", "pass", "skip")],
        },
    )
    suite.case(
        "one engine says pass and another says fail",
        1,
        {"bitwuzla": [safe], "yices": [("p1", "pass", "fail")]},
    )
    suite.case(
        "no engine answered a proof",
        1,
        {
            "bitwuzla": [("p1", "pass", "error")],
            "abc-bmc3": [("p1", "pass", "skip")],
        },
    )
    suite.case(
        "the only engine is broken",
        1,
        {"yices": [("p1", "pass", "error"), ("m1", "fail", "error")]},
    )
    suite.case(
        "the engines agree on pass where fail is wanted",
        1,
        {
            "bitwuzla": [("m1", "fail", "pass")],
            "yices": [("m1", "fail", "pass")],
        },
    )
    suite.case(
        "an engine that lacks a proof leaves it to the others",
        0,
        {"bitwuzla": [safe, ("p2", "pass", "pass")], "yices": [safe]},
    )
    suite.case("no result file at all", 1, {})


def run_broken_cases(suite: Suite) -> None:
    """Rode os casos em que os arquivos de resultado estão errados."""
    safe = ("p1", "pass", "pass")
    suite.case(
        "every engine stopped after only some proofs",
        1,
        {"yices": [safe], "bitwuzla": [safe]},
        truncated=("yices", "bitwuzla"),
    )
    suite.case(
        "one engine stopped early and another finished",
        1,
        {"yices": [safe], "bitwuzla": [safe]},
        truncated=("yices",),
    )
    suite.case(
        "every result file is empty",
        1,
        {"yices": []},
        truncated=("yices",),
    )
    suite.case(
        "one engine wrote an empty result file",
        1,
        {"bitwuzla": [safe], "yices": []},
        truncated=("yices",),
    )
    suite.case(
        "two result files for one engine",
        1,
        {"first/yices": [safe], "second/yices": [safe]},
    )
    suite.case(
        "the engines record different wanted verdicts",
        1,
        {"bitwuzla": [("p1", "fail", "pass")], "yices": [safe]},
    )
    suite.warned("a run without warnings is complete", 0, [])
    suite.warned("a run with a warning is refused", 1, ["WARNING"])


def main() -> int:
    """Rode todos os casos e devolva 1 se algum falhar."""
    with tempfile.TemporaryDirectory() as folder:
        suite = Suite(Path(folder))
        run_cases(suite)
        run_broken_cases(suite)
    if suite.failures == 0:
        print("aggregate: all tests passed")
        return 0
    print(f"aggregate: {suite.failures} test(s) failed")
    return 1


if __name__ == "__main__":
    sys.exit(main())
