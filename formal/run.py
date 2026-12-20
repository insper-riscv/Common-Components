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
milissegundos e rótulo. Só uma execução que passa por todas as provas
e mutantes fecha o arquivo com a linha "end". O formal/aggregate.py
junta esses arquivos entre os engines e recusa o que não a tem.

Um aviso é um erro (veja formal/prover.py). Os defeitos propositais que
as provas precisam pegar estão em formal/mutants.py.
"""

import os
import shutil
import sys

from config_proofs import prove_config_pkg
from model import OUT, FormalError
from mutants import MUTANTS
from proofs import (
    prove_clearable_register,
    prove_counter64,
    prove_flip_flop,
    prove_generic_register,
    prove_synchronizer,
    synthesize_mux_tree,
)
from prover import ENGINES, Formal, leave_virtualenv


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
    # Só chega aqui quem passou por tudo (veja formal/aggregate.py).
    with formal.results.open("a", encoding="utf-8") as handle:
        handle.write("end\n")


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
