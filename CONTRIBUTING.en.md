# Contribution Guide

🌐 [Português](CONTRIBUTING.md) · [English](CONTRIBUTING.en.md)

This document defines the mandatory coding (VHDL, C, Python, and Markdown), structural organization, documentation, and verification rules for any contribution to the `Common-Components` repository.

## 1. VHDL-2008 Standard and Synthesis Compatibility

All hardware code in the project is written and validated under the **IEEE 1076-2008 (VHDL-2008)** standard, compiled in GHDL with the `--std=08` flag, and synthesized in Quartus Prime.

| Rule | Specification |
| :--- | :--- |
| Language standard | VHDL-2008 (`--std=08`) across all `.vhd` files |
| Permitted IEEE packages | Only `ieee.std_logic_1164.all` and `ieee.numeric_std.all` |
| Prohibited packages | `std_logic_arith`, `std_logic_unsigned`, and `std_logic_signed` must never be used |
| Module instantiation | Direct entity instantiation (`inst_name : entity work.entity_name`) for all project code, without exception and without a `component` declaration. The only exception is the narrow list of vendor primitives with no entity visible to VHDL, defined in `vendor_primitives.yaml` of `riscv-tools`; `altsyncram` and `sld_virtual_jtag` (they require `library altera_mf;`) and `sdram_platform_pll` (no library) use `component`, because Quartus Lite 25.1 rejects direct instantiation of them (error 10481); the macros of the ASIC target (`rom_1r`, `sram_1rw`, `sram_2rw`, and `io_pad_bidir`) also use `component`, because they have no architecture. A generated and documented PLL goes in `tree.vhdl_style.exclude` of `paths.yaml` |
| Port mapping (`port map`) | Always associate by name (`i_port => signal`) and use intermediate signals for logical expressions or dynamic slices, because GHDL requires globally static expressions in port map actuals |
| `minimum` and `maximum` functions | Forbidden, because Quartus Lite refuses them (error 10482) and GHDL accepts them; use a local function with `if`. `make check` rejects their use |
| Latch prevention | Every signal assigned in a combinational process or conditional assignment must receive an explicit default value across all branches (`else` / `when others =>`) |

The reference standard is [IEEE Std 1076-2008, IEEE Standard VHDL Language Reference Manual](https://standards.ieee.org/ieee/1076/3666/). In academic work, cite it with the BibTeX entry below:

```bibtex
@misc{ieee1076,
  title        = {IEEE Standard VHDL Language Reference Manual},
  author       = {{IEEE}},
  year         = {2008},
  note         = {IEEE Std 1076-2008},
  howpublished = {\url{https://standards.ieee.org/ieee/1076/3666/}}
}
```

The organization into reusable blocks with explicit interfaces and parameters follows [IEEE Std 1685, IEEE Standard for IP-XACT](https://standards.ieee.org/ieee/1685/10583/), whose BibTeX entry is:

```bibtex
@misc{ieee1685,
  title        = {IEEE Standard for IP-XACT, Standard Structure for Packaging, Integrating, and Reusing IP within Tool Flows},
  author       = {{IEEE}},
  year         = {2022},
  note         = {IEEE Std 1685-2022},
  howpublished = {\url{https://standards.ieee.org/ieee/1685/10583/}}
}
```

The design-for-reuse methodology for hardware blocks follows the book *Reuse Methodology Manual for System-on-a-Chip Designs* (3rd edition, Springer, 2002) by Keating and Bricaud, a copyrighted work available only by purchase or through an institutional library:

```bibtex
@book{keating2002rmm,
  title     = {Reuse Methodology Manual for System-on-a-Chip Designs},
  author    = {Keating, Michael and Bricaud, Pierre},
  edition   = {3},
  year      = {2002},
  publisher = {Springer},
  isbn      = {978-1402071416}
}
```

## 2. C Standard and Test Programs

All C code in the project, wherever it lives (test programs, runtime, and platform startup code), is written under the **ISO/IEC 9899:2024 (C23)** standard and compiled with the `-std=c23` flag. C is the language of the programs that exercise the processor, and it is through them that the hardware modules are verified in simulation and on the board.

| Rule | Specification |
| :--- | :--- |
| Language standard | C23 (`-std=c23`) across all `.c` and `.h` files |
| Compiler extensions | Do not use GNU extensions when the standard has an equivalent |
| Standard library | picolibc, as provided by the Infra toolchain image |

The reference standard is [ISO/IEC 9899:2024, Programming languages: C](https://www.iso.org/standard/82075.html). In academic work, cite it with the BibTeX entry below:

```bibtex
@misc{iso9899,
  title        = {Programming languages --- C},
  author       = {{ISO/IEC}},
  year         = {2024},
  note         = {ISO/IEC 9899:2024},
  howpublished = {\url{https://www.iso.org/standard/82075.html}}
}
```

## 3. Mandatory VHDL Naming and Port Prefixes

All code identifiers must be written in **English**, whereas all comments and file headers must be written in **Portuguese**.

| VHDL Element | Convention | Examples |
| :--- | :--- | :--- |
| Entities, architectures, and packages | `snake_case` | `mux_2x1`, `generic_register`, `utils_pkg`, `rtl` |
| Input ports (`in`) | Mandatory `i_` prefix + `snake_case` | `i_clk`, `i_rst`, `i_enable`, `i_sel` |
| Output ports (`out`) | Mandatory `o_` prefix + `snake_case` | `o_d` |
| Generics | Descriptive `snake_case` | `data_width`, `selector_width`, `num_inputs`, `clear_value` |
| Constants (`constant`) | `UPPER_SNAKE_CASE` | `NO_RESET` |
| Types (`type`) | `snake_case` with `_t` suffix | `word_array_t` |
| Subtypes (`subtype`) | `snake_case` with `_st` suffix | `word_st`, `addr_st` |
| Internal signals and variables | `snake_case` | `load_enable`, `load_data`, `mux_levels` |
| Instance labels | `inst_` prefix + `snake_case` | `inst_register`, `inst_tree`, `inst_lo` |
| Generate labels | `gen_` prefix + `snake_case` | `gen_has_m`, `gen_lanes` |
| Process labels | `proc_` prefix + `snake_case`, mandatory on every process and repeated on `end process` | `proc_regs`, `proc_next_state`, `proc_sync_done` |

## 4. VHDL File Headers and Docstrings

### 4.1. Mandatory File Header

Every `.vhd` file must begin with a header block (`-- ====...====`) in Portuguese describing the architectural responsibility of the package or entity. No VHDL line is longer than 120 characters (the VSG default), no file exceeds 2000 lines and no process exceeds 500:

```vhdl
-- ============================================================================
-- <Short title of the package or entity>
-- ============================================================================
-- <Clear description in Portuguese of the module's role in the processor,
--  primary interfaces, cycle/latency invariants, or parameters.>
-- ============================================================================
```

Internal sections within an architecture must use single-hyphen dividers (`-- ----...----`).

### 4.2. Individual Docstring Above Every Declaration

Every individual `generic`, `port`, `constant`, `subtype`, `type`, `signal`, `alias`, and `variable` declaration must have its own descriptive comment in Portuguese on the line immediately above it. End-of-line inline comments do not replace the docstring above the declaration:

```vhdl
entity mux_2x1 is
    generic(
        -- Largura em bits dos barramentos de entrada e saída
        data_width : natural := 8
    );
    port(
        -- Entrada selecionada quando i_sel vale '0'
        i_d0  : in  std_logic_vector(data_width - 1 downto 0);
        -- Entrada selecionada quando i_sel vale '1'
        i_d1  : in  std_logic_vector(data_width - 1 downto 0);
        -- Bit seletor entre i_d0 ('0') e i_d1 ('1')
        i_sel : in  std_logic;
        -- Saída multiplexada resultante
        o_d   : out std_logic_vector(data_width - 1 downto 0)
    );
end entity mux_2x1;
```

## 5. Design for Reuse and Zero Duplication

The project follows the *Design for Reuse* practice described in the *Reuse Methodology Manual* (Keating and Bricaud). Each rule below translates into a criterion that can be checked in review:

| # | Rule | Review criterion |
| :--- | :--- | :--- |
| 1 | **Single-purpose blocks:** separate control, datapath, and protocol interface into distinct entities | An entity with more than one job must be split; a structural top level only connects instances |
| 2 | **Parameterization through `generic` and package constants:** no width, depth, or feature fixed inside the architecture | No magic literal in the logic; codes, addresses, and selectors live in constant packages |
| 3 | **Standardized, interchangeable interfaces:** entities with the same port signature can be swapped without changing whoever instantiates them | Changing a block's architecture must not change its ports or its externally observable behavior |
| 4 | **Lean ports:** the entity exposes only the ports and generics it uses | Signals or generics "for future use" do not belong in an entity |
| 5 | **Dependence on ports only:** the upper level knows the entity declaration, never the internals of its architecture | The top level never carries fine-grained implementation logic |
| 6 | **Composition with already verified leaf blocks:** reuse existing primitives | Do not reimplement with ad-hoc processes or operators what a primitive or an already computed signal provides |
| 7 | **A block exists exactly once:** Core, Memory, and Peripherals import these blocks as a submodule (`Common-Components`) | No other repository defines a generic block with the same role |

## 6. Organization Guides

The Python and Markdown rules are those of the organization guides, kept in [`insper-riscv/.github`](https://github.com/insper-riscv/.github/tree/main/contributing). This repository adds only what the other sections state.

| Language | Guide |
| :--- | :--- |
| Python (runner and tests in `tests/python/` and scripts in `formal/`) | [python.md](https://github.com/insper-riscv/.github/blob/main/contributing/en/python.md) |
| Markdown (`README`, `CONTRIBUTING`, `AUTHORS`, and `docs/`) | [markdown.md](https://github.com/insper-riscv/.github/blob/main/contributing/en/markdown.md) |
| VHDL | [vhdl.md](https://github.com/insper-riscv/.github/blob/main/contributing/en/vhdl.md), together with sections 1, 3, 4, and 5 of this document |
| C | [c.md](https://github.com/insper-riscv/.github/blob/main/contributing/en/c.md), together with section 2 of this document |

`README`, `CONTRIBUTING`, and `AUTHORS` keep mirrored versions in Portuguese (`*.md`) and English (`*.en.md`), and the documentation in `docs/` keeps the mirrored `docs/pt-br/` and `docs/en/` folders.

## 7. Mandatory Verification Before Opening a Pull Request

Any change to code, configuration, or documentation must pass the commands below without errors before submission:

```bash
riscv-tools --root . check-vhdl-style   # VHDL style (header, ports, docstrings, and naming)
riscv-tools --root . check-guides --lang python     # Python guide of the organization (after uv sync)
riscv-tools --root . check-guides --lang markdown   # Markdown guide of the organization
make check     # Check the VHDL-2008 syntax of all sources in topological order
make test      # Run the per-entity tests (cocotb + GHDL)
make paths     # Verify the paths of paths.yaml and the repository tree (riscv-tools check-tree)
make formal    # Run the formal proofs (SymbiYosys) with the engine of FORMAL_ENGINE (bitwuzla by default)
uv run --script formal/check_aggregate.py   # Test the aggregator of the formal proofs
```

The `VHDL: Formal (yices)`, `VHDL: Formal (bitwuzla)`, and `VHDL: Formal (abc-bmc3)` CI jobs run the proofs once per engine and the aggregator job `VHDL: Formal` decides from the results: every proof must have an answer, and the engines that answered must agree with each other and with the expected result. The name `VHDL: Formal` is the check the default-branch Only-PR ruleset requires, so renaming it means updating the ruleset too; the `VHDL: Formal (<engine>)` jobs are not required.

A warning in the formal run is an error. The formal flow scans the GHDL output and the Yosys and SymbiYosys logs after every step, including on the mutants, and fails pointing at the file and line of the warning. The fix is always in the code or in the properties, never in an option that hides the warning (`-Wno-*`). An engine closes its result file with the `end` line only when it reaches the end of every proof and mutant without a warning, and the aggregator rejects a file without it. The details are in [docs/en/formal/formal.md](docs/en/formal/formal.md).

The `Python: Lint` CI job installs the project with `uv sync --locked` and runs `riscv-tools --root . check-guides --lang python`, which executes the tools of the organization Python guide with its reference configuration. `pyproject.toml` holds only paths and exceptions of this repository, never a rule set. The job name is the check the default-branch Only-PR ruleset requires, so renaming it means updating the ruleset too. The `VHDL: Unit-Test` job installs the dependencies with `uv sync --locked --no-dev`.

The `Repository: Guides` and `Repository: Tree` jobs run in the `lint.yml` and `tree.yml` workflows, without going through `CI: Reuse`, and the ruleset does not require them. Each of these workflows starts with the `CI: Images` job, which resolves the digest of the `ci-vhdl` image. `Repository: Guides` runs `riscv-tools check-guides` over the Markdown, and `Python: Lint` stays the Python job. `Repository: Tree` runs `riscv-tools check-tree --kind common-components` (followed by `riscv-tools check-names`, which rejects old names), which checks the standard files, the mirror between `docs/pt-br` and `docs/en` and `paths.yaml`. Before the push, run `riscv-tools --root . check-guides --lang markdown` and fix whatever shows up, without suppressing the warning.

A pull request that changes code or configuration raises the version of `pyproject.toml`, and the same one in `uv.lock`, above the version on `main`; the `Repository: Version-Bump` job checks it. One that changes only documentation, `LICENSE`, `AUTHORS`, `CITATION.cff`, `codeclone.baseline.json`, `.github/`, or submodule pointers is exempt.

When adding, renaming, or removing any versioned file, immediately update:
- the block list of `README.md` and `README.en.md`
- `tests/python/tests.json`
- `paths.yaml`
- the source manifests of the repositories that import the block

The CI runs these checks on every pull request and on every push to `main`. On a pull request from someone outside the project, it starts only after a member who can merge approves the run in the pull request page.

## 8. Versions and Compatibility

The Core, Memory, Peripherals and Insper-RISC-V repositories consume this repository as a submodule, so the version number says what a new pointer can break. While the version is `0.x`, the second number changes when the interface breaks and the third when it does not.

| Change | Number that goes up |
| :--- | :--- |
| Renaming, removing, or changing the type, the default or the order of a port, a generic, an entity, a package or a public constant | Second number (`0.x.0`) |
| Changing the observable behavior of a block, including the accepted range of a generic | Second number (`0.x.0`) |
| Adding an entity, a port with a default, a generic with a default or a function | Third number (`0.x.y`) |
| Fixing a defect without changing the interface, and changing only a comment, a message text, documentation or a test | Third number (`0.x.y`) |

A change that breaks the interface is announced in `CHANGELOG.md`, with what to use instead, before it enters `main`. Each published version gets the tag `vX.Y.Z` on the commit that introduced it, `CITATION.cff` gets its `version` and `date-released`, and `CHANGELOG.md` moves the changes from "Não publicado" to the section of the version.

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](LICENSE).
