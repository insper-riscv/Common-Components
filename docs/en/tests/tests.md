# Block tests

🌐 [Português](../../pt-br/tests/tests.md) · [English](../../en/tests/tests.md)

## 1. What is tested

Every block of `src/`, except `virtual_jtag`, has an entity test in cocotb, simulated with GHDL. `virtual_jtag` depends on the `altera_mf` library of Intel and stays out of simulation.

Generics out of range have their own tests. The `GenericRanges` target of the catalog elaborates the adder, the registers, the multiplexers and the `synchronizer` with an invalid value and requires the failure, and checks that a `flip_flop` with `i_rst` unconnected is rejected. `onehot_decoder` and `config_pkg` check their own ranges in their targets.

| Path | Contents |
| :--- | :--- |
| `tests/python/unittests/` | The tests of each block. |
| `tests/python/tests.json` | The catalog, with the top level, sources and parameters of each target. |
| `tests/vhdl/` | Wrappers that flatten the types cocotb cannot see (`mux_tree`, `utils_pkg`, and `config_pkg`) and check the trace packages (`trace_pkg_tb`). |

## 2. Running

```bash
uv sync
make test              # every target of the catalog
make test TEST=Adder   # one target of the catalog
```

Each target compiles and simulates in its own folder, `tests/python/sim_build/<target>`, which holds its `results.xml` and `waves.ghw`. `make clean` removes these folders.

The tools come from the `ci-vhdl` image of the [Infra](https://github.com/insper-riscv/Infra) repository, the same one in which continuous integration runs.

See also [formal verification](../formal/formal.md).

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../LICENSE).
