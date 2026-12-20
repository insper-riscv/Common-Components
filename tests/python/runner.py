"""Execute os testes cocotb do tests.json, uma simulação por entidade.

Cada entrada do tests.json vira uma compilação e uma simulação, numa
pasta de build própria, com o nome da entrada.
"""

import argparse
import json
import os
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import cast

# O cocotb 2.0 moveu a API do runner de testes Python do pacote
# principal cocotb para o cocotb-tools, importado como
# cocotb_tools.runner.
from cocotb_tools.check_results import get_results
from cocotb_tools.runner import get_runner

TESTS_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[2]


@dataclass
class TestConfig:
    """Represente uma entrada do tests.json, o que compilar e rodar."""

    __test__ = False

    toplevel: str
    sources: list[str]
    test_module: str
    parameters: dict[str, bool | int | str] | None = None
    build_args: list[str] = field(default_factory=list[str])
    test_args: list[str] = field(default_factory=list[str])
    skip_reason: str | None = None


def build_directory(name: str) -> Path:
    """Retorne o diretório de build de uma entrada do tests.json."""
    return TESTS_ROOT / "python/sim_build" / name


def resolve_parameter(value: bool | int | str) -> str:
    """Converta um generic do tests.json em texto para o simulador."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    # Um caminho relativo ao diretório atual ou, senão, ao repositório.
    for candidate in (Path(value), REPO_ROOT / value):
        if candidate.exists():
            return str(candidate.resolve())
    return value


def run_cocotb_test(name: str, config: TestConfig) -> None:
    """Compile e simule uma entidade, falhando se um teste falhar."""
    runner = get_runner(os.getenv("SIM", "ghdl"))
    build_dir = build_directory(name)
    build_dir.mkdir(parents=True, exist_ok=True)
    parameters = {
        key: resolve_parameter(value)
        for key, value in (config.parameters or {}).items()
    }

    runner.build(
        vhdl_sources=[REPO_ROOT / src for src in config.sources],
        hdl_toplevel=config.toplevel,
        always=True,
        build_dir=build_dir,
        parameters=parameters,
        build_args=config.build_args,
    )

    wave_file = build_dir / "waves.ghw"
    results_xml = runner.test(
        hdl_toplevel=config.toplevel,
        hdl_toplevel_lang="vhdl",
        test_module=config.test_module,
        build_dir=build_dir,
        plusargs=[f"--wave={wave_file}"],
        test_args=config.test_args,
    )
    print(f"Waves: {wave_file} (gerado)")

    # O runner.test() retorna normalmente quando um teste cocotb
    # falha; as falhas aparecem apenas no results.xml.
    total, failed = get_results(results_xml)
    if failed:
        raise RuntimeError(f"{failed} of {total} cocotb tests failed")


def as_object(value: object, what: str) -> dict[str, object]:
    """Exija um objeto JSON e o devolva com chaves de texto."""
    if not isinstance(value, dict):
        raise TypeError(f"{what} deve ser um objeto")
    return cast("dict[str, object]", value)


def text_field(entry: dict[str, object], key: str) -> str:
    """Retorne o campo obrigatório ``key``, um texto."""
    value = entry.get(key)
    if not isinstance(value, str):
        raise TypeError(f"'{key}' deve ser um texto")
    return value


def list_field(entry: dict[str, object], key: str) -> list[str]:
    """Retorne o campo ``key``, uma lista de textos, vazia se faltar."""
    value = entry.get(key, [])
    if isinstance(value, list):
        items = cast("list[object]", value)
        if all(isinstance(item, str) for item in items):
            return cast("list[str]", items)
    raise TypeError(f"'{key}' deve ser uma lista de textos")


def parameters_field(
    entry: dict[str, object],
) -> dict[str, bool | int | str] | None:
    """Retorne os generics da entrada, ou None se não houver."""
    value = entry.get("parameters")
    if value is None:
        return None
    parameters = as_object(value, "'parameters'")
    for key, item in parameters.items():
        if not isinstance(item, (bool, int, str)):
            raise TypeError(f"o generic '{key}' tem um tipo não aceito")
    return cast("dict[str, bool | int | str]", parameters)


def to_config(value: object) -> TestConfig:
    """Monte um TestConfig de uma entrada, conferindo cada campo."""
    entry = as_object(value, "a entrada")
    if not entry.get("sources"):
        raise TypeError("'sources' é obrigatório")
    reason = None
    if entry.get("skip"):
        reason = str(entry.get("skip_reason", "no reason given"))
    return TestConfig(
        toplevel=text_field(entry, "toplevel"),
        sources=list_field(entry, "sources"),
        test_module=text_field(entry, "test_module"),
        parameters=parameters_field(entry),
        build_args=list_field(entry, "build_args"),
        test_args=list_field(entry, "test_args"),
        skip_reason=reason,
    )


def load_configs() -> dict[str, TestConfig]:
    """Leia o tests.json, encerrando com mensagem se ele falhar."""
    json_path = TESTS_ROOT / "python/tests.json"
    name = None
    try:
        with json_path.open() as handle:
            data: object = json.load(handle)
        configs: dict[str, TestConfig] = {}
        for name, entry in as_object(data, "a raiz").items():
            configs[name] = to_config(entry)
    except FileNotFoundError:
        sys.exit(f"Erro: Arquivo '{json_path}' não encontrado.")
    except json.JSONDecodeError:
        sys.exit(f"Erro: O arquivo JSON '{json_path}' está mal formatado.")
    except TypeError as error:
        where = f"{json_path}, entrada '{name}'" if name else str(json_path)
        sys.exit(f"Erro em {where}: {error}.")
    return configs


def run_all(configs: dict[str, TestConfig]) -> None:
    """Rode todo teste não pulado e saia com 1 se algum falhar."""
    print("Executando TODOS os testes definidos em tests.json...")
    failures: list[str] = []
    for name, config in configs.items():
        banner = "=" * 20
        if config.skip_reason is not None:
            print(f"\n{banner} PULANDO TESTE: {name.upper()} {banner}")
            print(f"[SKIP] {config.skip_reason}")
            continue
        print(f"\n{banner} INICIANDO TESTE: {name.upper()} {banner}")
        try:
            run_cocotb_test(name, config)
        except (RuntimeError, OSError, subprocess.SubprocessError) as error:
            failures.append(name)
            print(f"[ERRO] O teste '{name}' falhou: {error}")
        else:
            print(f"{'-' * 20} TESTE {name.upper()} FINALIZADO COM SUCESSO")
    print("\nTodos os testes foram executados.")
    if failures:
        sys.exit(f"[ERRO] {len(failures)} falharam: {', '.join(failures)}")


def run_one(name: str, config: TestConfig) -> None:
    """Rode um teste pelo nome, mesmo que o tests.json o marque skip."""
    print(f"Executando teste específico: {name}")
    if config.skip_reason is not None:
        print(f"[AVISO] '{name}' está marcado como skip")
        print(f"({config.skip_reason}); rodando mesmo assim, por ter sido")
        print("pedido explicitamente.")
    run_cocotb_test(name, config)
    print(f"\nTeste {name} finalizado.")


def main() -> None:
    """Interprete a linha de comando e rode um teste ou todos."""
    # O runner do cocotb passa o sys.path ao simulador, que importa os
    # módulos de teste a partir da raiz do repositório.
    if str(REPO_ROOT) not in sys.path:
        sys.path.append(str(REPO_ROOT))
    configs = load_configs()
    options = [*configs, "all"]
    parser = argparse.ArgumentParser(
        description="Runner de Testes Cocotb do Common-Components"
    )
    parser.add_argument(
        "test_name",
        nargs="?",
        default="all",
        help=f"Nome do teste a ser executado. Opções: {options}",
    )
    name = parser.parse_args().test_name
    if name == "all":
        run_all(configs)
    elif name in configs:
        run_one(name, configs[name])
    else:
        sys.exit(f"Erro: Teste '{name}' não encontrado. Opções: {options}")


if __name__ == "__main__":
    main()
