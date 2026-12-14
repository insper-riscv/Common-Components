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
| `CAP_` | Value derived from other constants, which nobody chooses |

The widths (`ADDR_BITS`, `XLEN`, `REG_BITS` and `NUM_REGS`), `INSTR_ON_BUS`, `DATA_ON_BUS`, the memory map and the composite constants `HAS_MULTIPLICATION` and `HAS_SSCOF` carry none of these prefixes.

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

`ISA_PROFILE` takes the name of a RISC-V profile, today `RVI20U32` (RV32 with the I base). With a name declared, `check_isa` fails the elaboration when an item of the profile is missing, with the name of the item, and also when the name is unknown. Empty, the default, checks no profile.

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

The package does not switch on a required extension by itself. Whoever writes it switches on both, and `check_isa` fails the elaboration when one is missing.

The declarations of the extensions, their lines in `isa_string` and the dependency `assert`s sit between the `extensions:begin` and `extensions:end` markers and come from the table of extensions of `riscv-tools`. To change one, edit the table in the `Tools` repository and run `riscv-tools --root . extensions --write`. `make check` fails when the package is out of date.

### 2.4. Memory system

An access to a region follows the region itself: the `BOOT_MEMORY` is always direct, the instruction memory and the data memory are direct or on the bus according to `INSTR_ON_BUS` and `DATA_ON_BUS`, and everything else goes on the bus. The region only selects the cache.

| Constant | Type | Default | Meaning | Requires |
| :--- | :--- | :--- | :--- | :--- |
| `INSTR_ON_BUS` | `boolean` | `false` | The instruction memory is reached through the bus (true) or through the direct port of the core (false) | |
| `DATA_ON_BUS` | `boolean` | `false` | The data memory is reached through the bus (true) or through the direct port of the core (false) | |
| `MEM_L1I` | `boolean` | `false` | Instruction cache | `INSTR_ON_BUS` |
| `MEM_L1D` | `boolean` | `false` | Data cache | `DATA_ON_BUS` |
| `I_CACHE_WINDOW_BITS` | `natural` | 12 | Width in bits of the address window of the instruction cache (12 = 4 KiB) | |
| `D_CACHE_WINDOW_BITS` | `natural` | 12 | Width in bits of the address window of the data cache (12 = 4 KiB) | |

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
| `HAS_MULTIPLICATION` | `ISA_M` or `ISA_ZMMUL` |
| `CAP_COUNTERS` | `ISA_ZICNTR` or `ISA_ZIHPM` |
| `HAS_SSCOF` | `ISA_SSCOFPMF`, `ISA_ZIHPM` and `PRIV_M_INTERRUPTS` |

### 2.7. Aliases

The package declares a second name for some of the constants, as a VHDL `alias`. Both names denote the same object, so they cannot differ. The value is written in the declaration of the constant, and a script that looks for the declaration by the alias does not find it and has to fail.

| Alias | Constant |
| :--- | :--- |
| `IS_64` | `RV64` |
| `IS_E` | `RVE` |
| `HAS_M` | `ISA_M` |
| `HAS_ZMMUL` | `ISA_ZMMUL` |
| `HAS_ZICSR` | `ISA_ZICSR` |
| `HAS_ZICNTR` | `ISA_ZICNTR` |
| `HAS_ZIHPM` | `ISA_ZIHPM` |
| `HAS_SSCOFPMF` | `ISA_SSCOFPMF` |
| `HAS_ZIFENCEI` | `ISA_ZIFENCEI` |
| `HAS_ZICCLSM` | `ISA_ZICCLSM` |
| `HAS_ZICOND` | `ISA_ZICOND` |
| `HAS_ZIMOP` | `ISA_ZIMOP` |
| `HAS_ZIHINTNTL` | `ISA_ZIHINTNTL` |
| `HAS_ZIHINTPAUSE` | `ISA_ZIHINTPAUSE` |
| `HAS_INTERRUPTS` | `PRIV_M_INTERRUPTS` |
| `HAS_ACCESS_FAULTS` | `PRIV_ACCESS_FAULTS` |
| `HAS_ICACHE` | `MEM_L1I` |
| `HAS_DCACHE` | `MEM_L1D` |
| `HAS_ANY_COUNTER` | `CAP_COUNTERS` |
| `FLASH_ON_BUS` | `INSTR_ON_BUS` |
| `RAM_ON_BUS` | `DATA_ON_BUS` |
| `FLASH_BASE` | `INSTR_BASE` |
| `FLASH_END` | `INSTR_END` |
| `RAM_BASE` | `DATA_BASE` |
| `RAM_END` | `DATA_END` |

## 3. Functions

| Function | Return | Description |
| :--- | :--- | :--- |
| `isa_string` | `string` | Name of the configured ISA in the canonical order of the extensions, such as `rv32im_zicclsm` |
| `check_isa` | `boolean` | Checks the dependencies and ranges below, fails the elaboration with `severity failure` when one does not hold, and returns `true` |

The top entity of the chain calls `check_isa` once, in the `generate` (`if check_isa generate`), and prints `isa_string` in a `report`. The call is not placed in a constant of the package, because GHDL warns that the function is called before its body is elaborated.

Conditions that `check_isa` requires.

| Condition | Failure message |
| :--- | :--- |
| `ISA_M` implies `ISA_ZMMUL` | `M exige Zmmul` |
| `ISA_ZICNTR` or `ISA_ZIHPM` imply `ISA_ZICSR` | `Zicntr e Zihpm exigem Zicsr` |
| `PRIV_M_INTERRUPTS` implies `ISA_ZICSR` | `Interrupcoes exigem Zicsr` |
| `ISA_SSCOFPMF` implies `ISA_ZIHPM` and `PRIV_M_INTERRUPTS` | `Sscofpmf exige Zihpm e interrupcoes` |
| `PRIV_ACCESS_FAULTS` implies `ISA_ZICSR` | `Falhas de acesso exigem Zicsr` |
| $ADDR\_BITS \le XLEN$ | `ADDR_BITS maior que XLEN` |
| $BOOT\_MEMORY\_BITS < ADDR\_BITS$ | `BOOT_MEMORY_BITS deve ser menor que ADDR_BITS` |
| $BOOT\_MEMORY\_BASE = 0$ | `A BOOT_MEMORY deve comecar no endereco 0` |
| $BOOT\_MEMORY\_END \le INSTR\_BASE$ | `A memoria de instruções deve comecar depois da BOOT_MEMORY` |
| $INSTR\_BASE < INSTR\_END$ | `A memoria de instruções deve ter tamanho positivo` |
| $INSTR\_END \le DATA\_BASE$ | `A memoria de instruções deve terminar antes da memoria de dados` |
| $DATA\_BASE < DATA\_END$ | `A memoria de dados deve ter tamanho positivo` |
| $DATA\_END \le 2^{ADDR\_BITS}$ | `A memoria de dados deve caber no espaço de endereços fisico` |
| `MEM_L1I` implies `INSTR_ON_BUS` | `Cache de instruções exige INSTR_ON_BUS` |
| `MEM_L1D` implies `DATA_ON_BUS` | `Cache de dados exige DATA_ON_BUS` |

## 4. Verification

`config_pkg_tb` exposes the constants as ports and checks, with an assertion, that each alias is worth the same as its constant. The entity test checks the default configuration, a copy of the package with every switch on and, with copies that change one constant, that the `check_isa` conditions on extension dependencies, address width, map order and caches stop the elaboration. The formal proof swaps the file in the source list for variants (`RV64` true with `ADDR_BITS` 40, and the E base), proves the width and map relations in each and checks that the invalid configurations are rejected.

## 5. Where it is used

| Repository | Files |
| :--- | :--- |
| Core | modules of `core/`, `shared/`, `trace/`, `I-E/` and `M/` and of the extension folders `Zicclsm/`, `Zicond/`, `Zicsr/`, `Zifencei/`, `Zihintntl/`, `Zihintpause/`, `Zihpm/` and `Zimop/` |
| Memory | modules of `RAM/SoC/`, `ROM/SoC/`, `cache/SoC/` and `barramento/SoC/` |
| Peripherals | peripherals of `src/` and testbenches of `tests/vhdl/` |
| Insper-RISC-V | map packages (`*_map_pkg.vhd`), tops of `src/` and testbenches of `tests/vhdl/`; each platform brings its own `config_pkg.vhd` |
| Common-Components | `counter64.vhd` and `tests/vhdl/config_pkg_tb.vhd` |

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../LICENSE).
