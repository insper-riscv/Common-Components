# Common-Components

🌐 [Português](README.md) · [English](README.en.md)

Common-Components is the library of generic VHDL blocks for the organization's RISC-V processors.

[Core](https://github.com/insper-riscv/Core), [Memory](https://github.com/insper-riscv/Memory), [Peripherals](https://github.com/insper-riscv/Peripherals), and [Insper-RISC-V](https://github.com/insper-riscv/Insper-RISC-V) import these blocks as a Git submodule. Each block therefore exists only once.

## 1. What is here

The blocks are in `src/`.

### 1.1. Registers and arithmetic

| Block | Function |
| :--- | :--- |
| `adder` | Unsigned adder of configurable width. |
| `counter64` | Counter of up to 64 bits, read and written in two halves. |
| `flip_flop` | 1-bit flip-flop with enable and asynchronous reset. |
| `generic_register` | Register of configurable width with enable and asynchronous reset. |
| `clearable_register` | Register with enable and synchronous clear. |

### 1.2. Selection and decoding

| Block | Function |
| :--- | :--- |
| `mux_2x1`, `mux_4x1`, `mux_8x1` | 2-, 4-, and 8-input multiplexers. |
| `mux_16x1`, `mux_32x1`, `mux_64x1` | 16-, 32-, and 64-input multiplexers. |
| `mux_tree` | Tree multiplexer with a configurable number of inputs. |
| `onehot_decoder` | Decoder from a binary index to one-hot. |

### 1.3. Signals and board

| Block | Function |
| :--- | :--- |
| `synchronizer` | Carries a signal from one clock domain to another. |
| `tristate_buffer_1bit` | 1-bit tri-state buffer. |
| `altera/virtual_jtag` | Intel Virtual JTAG, FPGA only (needs the `altera_mf` library). |

### 1.4. Packages

| Package | Function |
| :--- | :--- |
| `config_pkg` | Processor configuration: ISA base, extensions, caches, and memory map. |
| `rhti_pkg` | Interface between the hart and the trace encoder (`RHTI`). |
| `trace_control_pkg` | Trace control registers. |
| `trace_stream_pkg` | Stream between the trace encoder, funnel, and sinks. |
| `utils_pkg` | Helper types and functions, such as comparison, bit reduction, and `log2_ceil`. |

In `config_pkg`, the prefixes `ISA_`, `PRIV_`, and `MEM_` mark an extension, a privileged feature, and the memory system. The file here holds the default values, and each platform swaps it for its own version.

## 2. How to use and test

### 2.1. Use in a project

Add the repository as a submodule.

```bash
git submodule add https://github.com/insper-riscv/Common-Components.git src/common
```

The `provides` key of [paths.yaml](paths.yaml) lists, for each component, the sources in compilation order and the components it depends on.

### 2.2. Test

The required tools come in the `ci-vhdl` image of [Infra](https://github.com/insper-riscv/Infra). At the root of the cloned repository, open a shell in it.

```bash
docker run --rm -it --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -v "$PWD":/work -w /work ghcr.io/insper-riscv/ci-vhdl:latest bash
```

Inside it, run the checks.

```bash
uv sync      # Python dependencies
make check   # VHDL-2008 syntax
make test    # tests of every block (a single one: make test TEST=Adder)
make paths   # paths of paths.yaml and the repository tree
make formal  # formal proofs
```

## 3. Where to start

| I want to | Read |
| :--- | :--- |
| See the ports and behavior of a block | [Documentation index](docs/en/README.md) |
| Choose extensions and the memory map | [config_pkg](docs/en/packages/config_pkg.md) |
| Understand the tests | [Block tests](docs/en/tests/tests.md) |
| Understand the formal proofs | [Formal verification](docs/en/formal/formal.md) |
| Contribute | [Contribution guide](CONTRIBUTING.en.md) |

## 4. Authors and license

The authors are in [AUTHORS.en.md](AUTHORS.en.md) and the citation data in [CITATION.cff](CITATION.cff).

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](LICENSE).
