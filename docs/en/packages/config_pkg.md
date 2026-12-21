# config_pkg

🌐 [Português](../../pt-br/packages/config_pkg.md) · [English](../../en/packages/config_pkg.md)

## 1. Purpose

Package of elaboration constants that mirrors, in VHDL, the configuration chosen by `platform.yaml`: the ISA base, the physical address width, the extensions, the caches and the memory map in bytes. Every module reads the constants and uses `generate` on them, so a disabled extension generates no logic. The package types `word_st`, `reg_st`, `addr_st` and `map_addr_st` are the data, register index and address types of every module.

Common-Components ships the package with the default values (RV32I with Zicclsm, 32-bit address), which the module tests use. A platform top and the formal proofs swap this file, in the source list, for a generated version with the same unit name and the same constants. The package is not generic because Quartus Prime Lite rejects generic packages.

The following prefixes mark what a constant switches on.

| Prefix | What it switches on |
| :--- | :--- |
| `RV` | ISA base |
| `ISA_` | ISA extension |
| `PRIV_` | Feature of the privileged architecture |
| `MEM_` | Memory system |
| `MUL_` | Multiplier circuit |
| `DIV_` | Divider circuit |
| `DBG_` | Debug and trace |
| `CAP_` | Value derived from other constants, which nobody chooses |

The widths (`ADDR_BITS`, `XLEN`, `REG_BITS` and `NUM_REGS`) and the memory map carry none of these prefixes.

## 2. Parameters

Each parameter is a constant of the package. The value column shows the default of this repository.

### 2.1. Base and width

| Constant | Type | Default | Range | Meaning |
| :--- | :--- | :--- | :--- | :--- |
| `RV64` | `boolean` | `false` | | 64-bit base (RV64) when true, 32-bit base (RV32) when false |
| `RVE` | `boolean` | `false` | | E base, with 16 registers, when true; I base, with 32, when false |
| `ADDR_BITS` | `natural` | `XLEN` | what the map needs, up to `XLEN` | Width of the physical address, in bits |
| `XLEN` | `natural` | 32 | 32 or 64 | Width of the data word, the logical PC and the registers, derived from `RV64` |
| `REG_BITS` | `natural` | 5 | 4 or 5 | Width of the register index, derived from `RVE` |
| `NUM_REGS` | `natural` | 32 | 16 or 32 | Number of general-purpose registers, $2^{REG\_BITS}$ |

$$XLEN = \begin{cases} 64 & RV64 \\ 32 & \text{otherwise} \end{cases} \qquad REG\_BITS = \begin{cases} 4 & RVE \\ 5 & \text{otherwise} \end{cases}$$

The core has no MMU or paging: the address of an access is a register plus an immediate, computed in `XLEN` bits. The physical bus can be narrower than `XLEN`, so `ADDR_BITS` goes up to `XLEN` with no fixed minimum: the memory map has to fit in $2^{ADDR\_BITS}$ bytes, and a 40-bit physical address only exists on the 64-bit base. An access above `ADDR_BITS` belongs to no region and is never cut down to an address that exists. In the hand-written map, each base and end goes through `resize_exact`, from `utils_pkg`, which stops the elaboration when the value does not fit.

`ISA_PROFILE` takes the name of a RISC-V profile, `RVI20U32`, `MC100-32` or `MC200-32` (all RV32 with the I base). `RVI20U32` requires only the I base, and M, C, Zifencei, Zicntr and Zihpm are optional in it; `MC100-32` and `MC200-32` require the extensions of the extensions table. With a name declared, `check_config` fails the elaboration when an item that the profile requires is missing, with the name of the item, and also when the name is unknown. Empty, the default, checks no profile.

### 2.2. Subtypes

| Subtype | Definition | Description |
| :--- | :--- | :--- |
| `word_st` | `std_logic_vector(XLEN-1 downto 0)` | Data word |
| `reg_st` | `std_logic_vector(REG_BITS-1 downto 0)` | Register index |
| `addr_st` | `std_logic_vector(ADDR_BITS-1 downto 0)` | Physical address |
| `map_addr_st` | `unsigned(ADDR_BITS downto 0)` | Map address in bytes, with one extra bit to represent the exclusive end $2^{ADDR\_BITS}$ |

### 2.3. Extensions and core options

All are `boolean`. The default is true for `ISA_ZICCLSM` and false for the others.

| Constant | Meaning | Requires |
| :--- | :--- | :--- |
| `ISA_M` | Multiplication and division | `ISA_ZMMUL` |
| `ISA_ZMMUL` | Multiplication, contained in M | |
| `ISA_ZICSR` | Zicsr and machine-mode exception handling | |
| `ISA_ZICNTR` | `mcycle`, `minstret` and `time` counters | `ISA_ZICSR` |
| `ISA_ZIHPM` | Event counters | `ISA_ZICSR` |
| `ISA_ZIMOP` | `mop.r.n` and `mop.rr.n` | |
| `ISA_ZICOND` | `czero.eqz` and `czero.nez` | |
| `ISA_ZIHINTNTL` | `ntl.*` hints | |
| `ISA_ZIHINTPAUSE` | `pause` hint | |
| `ISA_ZIFENCEI` | `fence.i` | |
| `ISA_ZICCLSM` | Misaligned access to main memory in hardware | |
| `ISA_SSCOFPMF` | Event counter overflow | `ISA_ZIHPM` and `PRIV_M_INTERRUPTS` |
| `PRIV_M_INTERRUPTS` | Machine interrupts (`mip` and `mie`) | `ISA_ZICSR` |
| `PRIV_ACCESS_FAULTS` | Access faults (causes 1, 5 and 7) outside the valid map | `ISA_ZICSR` |

The package does not switch on a required extension by itself. Whoever writes it switches on both, and `check_config` fails the elaboration when one is missing.

The declarations of the extensions, their lines in `isa_string` and the dependency `assert`s sit between the `extensions:begin` and `extensions:end` markers and come from the table of extensions of `riscv-tools`. To change one, edit the table in the `Tools` repository and run `riscv-tools --root . extensions --write`. `make check` fails when the package is out of date.

### 2.4. Memory system

An access to a region follows the region itself: the `BOOT_MEMORY` is always direct, the instruction memory and the data memory are direct or on the bus according to `MEM_INSTR_ON_BUS` and `MEM_DATA_ON_BUS`, and everything else goes on the bus. The region only selects the cache.

| Constant | Type | Default | Meaning | Requires |
| :--- | :--- | :--- | :--- | :--- |
| `MEM_INSTR_ON_BUS` | `boolean` | `false` | The instruction memory is reached through the bus (true) or through the direct port of the core (false) | |
| `MEM_DATA_ON_BUS` | `boolean` | `false` | The data memory is reached through the bus (true) or through the direct port of the core (false) | |
| `MEM_L1I` | `boolean` | `false` | Instruction cache | `MEM_INSTR_ON_BUS` |
| `MEM_L1D` | `boolean` | `false` | Data cache | `MEM_DATA_ON_BUS` |
| `MEM_L1I_WINDOW_BITS` | `natural` | 26 | Width in bits of the tag window of the instruction cache, from 26 (64 MiB) to 29 (512 MiB), or `ADDR_BITS` when below 26 | |
| `MEM_L1D_WINDOW_BITS` | `natural` | 26 | Width in bits of the tag window of the data cache, from 26 (64 MiB) to 29 (512 MiB), or `ADDR_BITS` when below 26 | |

The tag window is the address region, aligned to $2^{N}$ bytes, that the tag of the cache covers, and the same meaning holds for the instruction cache and the data cache. With the platform generated by `Tools`, the value is the smallest width from 26 to 29 in which the instruction and data regions each fit one window, and it never exceeds `ADDR_BITS`. With `ADDR_BITS` of 26 or more, `check_config` accepts 26 to 29; below that, it also accepts `ADDR_BITS` itself.

### 2.5. Memory map

Addresses are `map_addr_st`, in bytes. The map is increasing and fits in the space of $2^{ADDR\_BITS}$ bytes.

| Constant | Type | Default | Meaning |
| :--- | :--- | :--- | :--- |
| `BOOT_MEMORY_BITS` | `natural` | 12 | The `BOOT_MEMORY` occupies $[0, 2^{BOOT\_MEMORY\_BITS})$ |
| `BOOT_MEMORY_BASE` | `map_addr_st` | `0` | Base of the `BOOT_MEMORY`, always address 0 |
| `BOOT_MEMORY_END` | `map_addr_st` | `0x1000` | Exclusive end of the `BOOT_MEMORY`, $2^{BOOT\_MEMORY\_BITS}$ |
| `INSTR_BASE` | `map_addr_st` | `0x1000` | Base of the instruction memory, right after the `BOOT_MEMORY` |
| `INSTR_END` | `map_addr_st` | `0x8000` | Exclusive end of the instruction memory |
| `DATA_BASE` | `map_addr_st` | `0x8000` | Base of the data memory |
| `DATA_END` | `map_addr_st` | `0x40000000` | Exclusive end of the data memory |

### 2.6. Composite constants

| Constant | Definition |
| :--- | :--- |
| `CAP_COUNTERS` | `ISA_ZICNTR` or `ISA_ZIHPM` |
| `CAP_B` | `ISA_ZBA`, `ISA_ZBB` and `ISA_ZBS`, the set of the letter B |

### 2.7. Bit manipulation, compressed instructions and privileged mode

They are `boolean` and false by default. The extension table of `riscv-tools` marks as `planned` the ones without hardware (`ISA_ZILSD`, `ISA_ZCLSD`, `ISA_SMEPMP`, `ISA_SDTRIG` and `ISA_SDEXT`), and the Tools turn them on in no platform or variant.

| Constant | Meaning | Requires |
| :--- | :--- | :--- |
| `ISA_B` | B extension | `ISA_ZBA`, `ISA_ZBB` and `ISA_ZBS` |
| `ISA_ZBA` | Address generation | |
| `ISA_ZBB` | Basic bit manipulation | |
| `ISA_ZBS` | Single-bit instructions | |
| `ISA_ZBC` | Carry-less multiplication | `ISA_ZBKC` |
| `ISA_ZBKB` | Bit manipulation for cryptography | |
| `ISA_ZBKC` | Carry-less multiplication for cryptography | |
| `ISA_ZBKX` | Crossbar permutation | |
| `ISA_ZCA` | Compressed integer instructions | |
| `ISA_ZCB` | More compressed instructions | `ISA_ZCA` |
| `ISA_ZCMP` | `push`, `pop` and paired moves | `ISA_ZCA` |
| `ISA_ZCMT` | Table jump | `ISA_ZCA` and `ISA_ZICSR` |
| `ISA_ZCMOP` | Compressed may-be-operations | `ISA_ZCA` |
| `ISA_ZCE` | Zce group | `ISA_ZCA`, `ISA_ZCB`, `ISA_ZCMP` and `ISA_ZCMT` |
| `ISA_C` | C extension, another name of Zca | `ISA_ZCA` |
| `ISA_ZILSD` | Load and store of 32-bit pairs | `RV64` false |
| `ISA_ZCLSD` | Compressed load and store of pairs | `ISA_ZILSD`, `ISA_ZCA` and `RV64` false |
| `ISA_ZTSO` | Total store ordering memory model | |
| `ISA_U` | User mode | `ISA_ZICSR` |
| `ISA_SMEPMP` | PMP that also restricts machine mode | `PRIV_PMP_ENTRIES` above 0 |
| `ISA_SDEXT` | Debug mode: halt, single step and debug CSRs | `ISA_ZICSR` |
| `ISA_SDTRIG` | Debug triggers | `ISA_ZICSR` and `DBG_TRIGGERS` above 0 |
| `ISA_SMRNMI` | Resumable non-maskable interrupts | `ISA_ZICSR` |

### 2.8. Circuit and size parameters

The table marks all of them as `planned`, and `--set` of the Tools does not accept them.

| Constant | Values | Default | Meaning | A value other than the default requires |
| :--- | :--- | :--- | :--- | :--- |
| `MUL_IMPL` | `FPGA_DSP`, `ASIC_ITER`, `ASIC_TREE`, `ASIC_SYNTH` | `FPGA_DSP` | Multiplier circuit | |
| `MUL_RADIX` | 2, 4 | 2 | Radix of the Booth recoder | `MUL_IMPL` in `ASIC_ITER` or `ASIC_TREE` |
| `MUL_STAGES` | 1 to 4 | 2 | Pipeline stages of the multiplier | `MUL_IMPL` in `ASIC_TREE` or `ASIC_SYNTH` |
| `DIV_IMPL` | `ITER` | `ITER` | Divider circuit | |
| `DIV_RADIX` | 2, 4 | 2 | Radix of the divider | |
| `PRIV_PMP_ENTRIES` | 0, 16, 64 | 0 | PMP entries | `ISA_ZICSR` |

### 2.9. Debug and trace parameters

The table marks them all as `planned`, and the Tools accept them in no platform or variant. The requirement column holds for a value other than the default.

| Constant | Values | Default | Meaning | Requires |
| :--- | :--- | :--- | :--- | :--- |
| `DBG_MODULE` | `false`, `true` | `false` | Debug Module | `ISA_SDEXT` |
| `DBG_JTAG` | `NONE`, `PINS`, `VIRTUAL` | `NONE` | JTAG transport | `DBG_MODULE` |
| `DBG_TRIGGERS` | 0 to 8 | 0 | `mcontrol6` triggers | `ISA_SDTRIG` |
| `DBG_TRACE` | `false`, `true` | `false` | Trace encoder |  |
| `DBG_TRACE_FORMAT` | `ETRACE`, `NTRACE` | `ETRACE` | Trace format | `DBG_TRACE` |
| `DBG_TRACE_SINK` | `RAM`, `SMEM`, `PIB`, `ATB` | `RAM` | Sink; `check_config` refuses `SMEM` | `DBG_TRACE`; `PIB` with width 0 is the serial mode |
| `DBG_TRACE_RAM_KB` | 0 or a power of 2 up to 1024 | 4 | Trace RAM in KiB | `DBG_TRACE`; above 0 with the `RAM` sink |
| `DBG_TRACE_RETURN_MODE` | `NONE`, `COUNTER`, `PARTIAL`, `FULL` | `NONE` | Implicit return | `DBG_TRACE` and `DBG_TRACE_RETURN_STACK` above 0 |
| `DBG_TRACE_RETURN_STACK` | 0 to 7 | 0 | Exponent of the return stack or counter | `DBG_TRACE` and `DBG_TRACE_RETURN_MODE` other than `NONE` when above 0; up to 5 with `NTRACE` and implicit return |
| `DBG_TRACE_BPRED_BITS` | 0 to 7 | 0 | Branch predictor | `DBG_TRACE` and `ETRACE` |
| `DBG_TRACE_JTC_BITS` | 0 to 7 | 0 | Jump target cache | `DBG_TRACE` and `ETRACE` |
| `DBG_TRACE_TIME_BITS` | 0, 16, 32, 48 | 0 | Timestamp | `DBG_TRACE` |
| `DBG_TRACE_CONTEXT_BITS` | 0, 32 | 0 | Width of the context in the E-Trace packets; 0 leaves the context out | `DBG_TRACE` and `ETRACE` |
| `DBG_TRACE_DATA` | `false`, `true` | `false` | Data trace | `DBG_TRACE` and `ETRACE` |
| `DBG_TRACE_PIB_WIDTH` | 0, 1, 2, 4, 8, 16 | 0 | Width of the parallel output | `DBG_TRACE`; 8 and 16 need `MICTOR38` |
| `DBG_TRACE_NTRACE_MODE` | `BTM`, `HTM`, `BOTH` | `BOTH` | N-Trace modes | `DBG_TRACE` and `NTRACE` |
| `DBG_TRACE_CONNECTOR` | `NONE`, `MIPI20`, `MICTOR38` | `NONE` | Trace connector | `DBG_TRACE` |

## 3. Functions

| Function | Return | Description |
| :--- | :--- | :--- |
| `isa_string` | `string` | Name of the configured ISA in the naming order of the specification (letters, `Z` extensions by category and then alphabetically, and then `S`), such as `rv32im_zicclsm`. The C extension appears as `_zca` |
| `check_config` | `boolean` | Checks the dependencies and ranges below, fails the elaboration with `severity failure` when one does not hold, and returns `true` |

The top entity of the chain calls `check_config` once, in the `generate` (`if check_config generate`), and prints `isa_string` in a `report`. The call is not placed in a constant of the package, because GHDL warns that the function is called before its body is elaborated.

Conditions that `check_config` requires.

| Condition | Failure message |
| :--- | :--- |
| `ISA_PROFILE` empty or with the name of a profile of section 2.1 | `ISA_PROFILE desconhecido` |
| With a profile declared, the configuration has every item of it | name of the profile, `exige` and the missing item |
| `ISA_M` implies `ISA_ZMMUL` | `M exige Zmmul` |
| `ISA_ZICNTR` or `ISA_ZIHPM` imply `ISA_ZICSR` | `Zicntr e Zihpm exigem Zicsr` |
| `PRIV_M_INTERRUPTS` implies `ISA_ZICSR` | `Interrupcoes exigem Zicsr` |
| `ISA_SSCOFPMF` implies `ISA_ZIHPM` and `PRIV_M_INTERRUPTS` | `Sscofpmf exige Zihpm e interrupcoes` |
| `PRIV_ACCESS_FAULTS` implies `ISA_ZICSR` | `Falhas de acesso exigem Zicsr` |
| `ISA_B` implies `ISA_ZBA`, `ISA_ZBB` and `ISA_ZBS` | `B exige Zba, Zbb e Zbs` |
| `ISA_ZBC` implies `ISA_ZBKC` | `Zbc exige Zbkc` |
| `ISA_ZCB`, `ISA_ZCMP`, `ISA_ZCMT` or `ISA_ZCMOP` imply `ISA_ZCA` | `Zcb, Zcmp, Zcmt e Zcmop exigem Zca` |
| `ISA_ZCMT` implies `ISA_ZICSR` | `Zcmt exige Zicsr` |
| `ISA_ZCE` implies `ISA_ZCA`, `ISA_ZCB`, `ISA_ZCMP` and `ISA_ZCMT` | `Zce exige Zca, Zcb, Zcmp e Zcmt` |
| `ISA_U` implies `ISA_ZICSR` | `Modo U exige Zicsr` |
| `ISA_SMRNMI` implies `ISA_ZICSR` | `Smrnmi exige Zicsr` |
| `ISA_C` implies `ISA_ZCA` | `C exige Zca` |
| `ISA_ZCLSD` implies `ISA_ZILSD` and `ISA_ZCA` | `Zclsd exige Zilsd e Zca` |
| `ISA_ZILSD` and `ISA_ZCLSD` imply `RV64` false | name of the constant followed by `so existe em RV32` |
| `ISA_SMEPMP` implies `PRIV_PMP_ENTRIES` above 0 | `ISA_SMEPMP exige PRIV_PMP_ENTRIES maior que 0` |
| `ISA_SDEXT` implies `ISA_ZICSR` | `Sdext exige Zicsr` |
| `ISA_SDTRIG` implies `ISA_ZICSR` | `Sdtrig exige Zicsr` |
| Conditions of the last column of section 2.9, and `ISA_SDTRIG` implies `DBG_TRIGGERS` above 0 | name of the parameter and what it requires |
| With `PRIV_PMP_ENTRIES` above 0, $ADDR\_BITS$ up to 34 in RV32 and 56 in RV64 | `ADDR_BITS acima do limite do PMP, 34 bits em RV32 e 56 em RV64` |
| `MUL_RADIX`, `MUL_STAGES`, `DIV_RADIX` and `PRIV_PMP_ENTRIES` within the values of section 2.8 | name of the parameter followed by the accepted values |
| `DBG_TRIGGERS`, `DBG_TRACE_RAM_KB`, `DBG_TRACE_RETURN_STACK`, `DBG_TRACE_BPRED_BITS`, `DBG_TRACE_JTC_BITS`, `DBG_TRACE_TIME_BITS`, `DBG_TRACE_CONTEXT_BITS` and `DBG_TRACE_PIB_WIDTH` within the values of section 2.9 | name of the parameter followed by the accepted values |
| `DBG_TRACE_SINK` other than `SMEM` | `DBG_TRACE_SINK ainda nao aceita SMEM` |
| Conditions of the last column of section 2.8 | name of the parameter and what it requires |
| $ADDR\_BITS \le XLEN$ | `ADDR_BITS maior que XLEN` |
| `MEM_L1I_WINDOW_BITS` and `MEM_L1D_WINDOW_BITS` from 26 to 29, or equal to `ADDR_BITS` when it is below 26 | name of the constant followed by the accepted range |
| $BOOT\_MEMORY\_BITS < ADDR\_BITS$ | `BOOT_MEMORY_BITS deve ser menor que ADDR_BITS` |
| $BOOT\_MEMORY\_BASE = 0$ | `A BOOT_MEMORY deve comecar no endereco 0` |
| $BOOT\_MEMORY\_END \le INSTR\_BASE$ | `A memoria de instruções deve comecar depois da BOOT_MEMORY` |
| $INSTR\_BASE < INSTR\_END$ | `A memoria de instruções deve ter tamanho positivo` |
| $INSTR\_END \le DATA\_BASE$ | `A memoria de instruções deve terminar antes da memoria de dados` |
| $DATA\_BASE < DATA\_END$ | `A memoria de dados deve ter tamanho positivo` |
| $DATA\_END \le 2^{ADDR\_BITS}$ | `A memoria de dados deve caber no espaço de endereços fisico` |
| `MEM_L1I` implies `MEM_INSTR_ON_BUS` | `Cache de instruções exige MEM_INSTR_ON_BUS` |
| `MEM_L1D` implies `MEM_DATA_ON_BUS` | `Cache de dados exige MEM_DATA_ON_BUS` |

## 4. Verification

`config_pkg_tb` exposes the constants as ports. The entity test checks the default configuration, a copy of the package with every switch on and, with copies that change one constant, that the `check_config` conditions on profiles, extension dependencies, parameter ranges, address width, map order and caches stop the elaboration. The formal proof swaps the file in the source list for variants (`RV64` true with `ADDR_BITS` 40, the E base, and `ADDR_BITS` 14 with a compact map), proves the width and map relations in each and checks that the invalid configurations are rejected.

## 5. Where it is used

| Repository | Files |
| :--- | :--- |
| Core | modules of `core/`, `shared/`, `trace/`, `I-E/` and `M/` and of the extension folders `Zicclsm/`, `Zicond/`, `Zicsr/`, `Zifencei/`, `Zihintntl/`, `Zihintpause/`, `Zihpm/` and `Zimop/` |
| Memory | modules of `RAM/SoC/`, `ROM/SoC/`, `cache/SoC/` and `barramento/SoC/` |
| Peripherals | peripherals of `src/` and testbenches of `tests/vhdl/` |
| Insper-RISC-V | map packages (`*_map_pkg.vhd`), tops of `src/` and testbenches of `tests/vhdl/`; each platform brings its own `config_pkg.vhd` |
| Common-Components | `counter64.vhd`, `rhti_pkg.vhd`, `trace_stream_pkg.vhd`, `tests/vhdl/config_pkg_tb.vhd` and `tests/vhdl/trace_pkg_tb.vhd` |

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../LICENSE).
