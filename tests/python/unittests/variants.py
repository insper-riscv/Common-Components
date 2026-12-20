"""Elaboração de variantes do config_pkg com o GHDL.

Uma variante é uma cópia do pacote com constantes trocadas, elaborada
e simulada junto com um testbench.
"""

import re
import shutil
import subprocess
import tempfile
from collections.abc import Sequence
from pathlib import Path

from tests.python.unittests.checks import check_equal, check_true

ROOT = Path(__file__).resolve().parents[3]
# Pacotes que um testbench do config_pkg precisa, o config_pkg por
# último.
CONFIG_SOURCES = ("src/utils_pkg.vhd", "src/config_pkg.vhd")
CONFIG_TESTBENCH = "tests/vhdl/config_pkg_tb.vhd"


def set_constant(text: str, name: str, value: str) -> str:
    """Retorne o texto com o valor inicial de uma constante trocado.

    Parameters
    ----------
    text : str
        Fonte do pacote.
    name : str
        Nome da constante.
    value : str
        Novo valor, em VHDL.

    Returns
    -------
    str
        O fonte com a constante trocada.

    Raises
    ------
    AssertionError
        Quando a constante não é achada.
    """
    pattern = rf"(constant {name}\s*:\s*[^:]+?:= )([^;]*?)(;)"
    if name.endswith(("_END", "_BASE")):
        pattern = rf"(constant {name}\s*:\s*map_addr_st := )([^;]*?)(;)"
        value = f"resize_exact(unsigned'({value}), ADDR_BITS + 1)"
    new, count = re.subn(pattern, rf"\g<1>{value}\g<3>", text, count=1)
    check_equal(count, 1, name)
    return new


def elaborate(
    overrides: tuple[tuple[str, str], ...],
    testbench: str = CONFIG_TESTBENCH,
    sources: Sequence[str] = (),
    generics: Sequence[str] = (),
) -> tuple[int, str]:
    """Elabore um testbench com as trocas e retorne o status.

    O testbench tem o nome de entidade do arquivo. Os fontes extras vêm
    depois do config_pkg, e os generics, na forma `nome=valor`, valem
    para a simulação.

    Parameters
    ----------
    overrides : tuple of tuple of str and str
        Constantes trocadas, em pares de nome e valor.
    testbench : str, optional
        Arquivo do testbench, por padrão o do config_pkg.
    sources : Sequence of str, optional
        Fontes extras, depois do config_pkg.
    generics : Sequence of str, optional
        Generics da simulação, na forma `nome=valor`.

    Returns
    -------
    tuple of int and str
        O status do GHDL e a saída do comando que falhou, ou 0 e um
        texto vazio.
    """
    utils, config = CONFIG_SOURCES
    text = (ROOT / config).read_text(encoding="utf-8")
    for name, value in overrides:
        text = set_constant(text, name, value)
    with tempfile.TemporaryDirectory() as work:
        variant = Path(work) / "config_pkg.vhd"
        variant.write_text(text, encoding="utf-8")
        files = [str(ROOT / utils), str(variant)]
        files += [str(ROOT / name) for name in (*sources, testbench)]
        return _run_ghdl(work, Path(testbench).stem, files, generics)


def simulate(
    top: str,
    sources: Sequence[str],
    generics: Sequence[str] = (),
    text: str = "",
) -> tuple[int, str]:
    """Elabore e simule um topo sobre os fontes e retorne o status.

    Um testbench dado em `text` é escrito num arquivo temporário e
    analisado depois dos fontes. Os generics, na forma `nome=valor`,
    valem para a simulação.

    Parameters
    ----------
    top : str
        Entidade de topo.
    sources : Sequence of str
        Fontes VHDL, na ordem de análise.
    generics : Sequence of str, optional
        Generics da simulação, na forma `nome=valor`.
    text : str, optional
        Fonte de um testbench, por padrão nenhum.

    Returns
    -------
    tuple of int and str
        O status do GHDL e a saída do comando que falhou, ou 0 e um
        texto vazio.
    """
    with tempfile.TemporaryDirectory() as work:
        files = [str(ROOT / name) for name in sources]
        if text:
            bench = Path(work) / f"{top}.vhd"
            bench.write_text(text, encoding="utf-8")
            files.append(str(bench))
        return _run_ghdl(work, top, files, generics)


def _run_ghdl(
    work: str, top: str, files: list[str], generics: Sequence[str]
) -> tuple[int, str]:
    """Analise, elabore e simule o topo, parando no primeiro erro."""
    ghdl = shutil.which("ghdl")
    check_true(ghdl is not None, "ghdl not found")
    flags = ["--std=08", f"--workdir={work}"]
    run_flags = [f"-g{item}" for item in generics]
    for command in (
        [str(ghdl), "-a", *flags, *files],
        [str(ghdl), "-e", *flags, top],
        [str(ghdl), "-r", *flags, top, *run_flags, "--stop-time=1ns"],
    ):
        done = subprocess.run(
            command, capture_output=True, text=True, check=False
        )
        if done.returncode != 0:
            return done.returncode, done.stdout + done.stderr
    return 0, ""
