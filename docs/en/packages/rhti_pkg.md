# rhti_pkg

🌐 [Português](../../pt-br/packages/rhti_pkg.md) · [English](../../en/packages/rhti_pkg.md)

## 1. Purpose

Widths, encodings, and records of the signals the hart hands to the trace encoder, as defined by the *RISC-V Hart to Trace Encoder Interface* (`RHTI`) 1.0. E-Trace and N-Trace use the same interface.

## 2. Interface parameters

The hart retires one instruction per cycle. There is a single block per cycle and a single data access, in the unified form.

| Specification parameter | Constant | Value |
| :--- | :--- | :--- |
| `itype_width_p` | `RHTI_ITYPE_WIDTH` | 4 |
| `iaddress_width_p` | `XLEN` of `config_pkg` | 32 or 64 |
| `iaddress_lsb_p` | `RHTI_IADDR_LSB` | 1 with `ISA_ZCA`, 2 without |
| `ecause_width_p` | `RHTI_ECAUSE_WIDTH` | 5 |
| `privilege_width_p` | `RHTI_PRIV_WIDTH` | 2 |
| `context_width_p` | `RHTI_CONTEXT_WIDTH` | 32 |
| `ctype_width_p` | `RHTI_CTYPE_WIDTH` | 2 |
| maximum `time_width_p` | `RHTI_TIME_WIDTH` | 48 |
| `dtype_width_p` | `RHTI_DTYPE_WIDTH` | 4 |
| `dsize_width_p` | `RHTI_DSIZE_WIDTH` | 2 |
| interface `data_width_p` | `RHTI_DATA_WIDTH` | $2 \times \mathrm{XLEN}$ |

The 4-bit `itype` tells calls, returns, and co-routine swaps apart, which implicit return requires. The data in `te_data` packets has `XLEN` bits; the doubled width belongs to the interface only, which carries the operand and the loaded data of a CSR or atomic access in the same cycle. Of the `RHTI_CONTEXT_WIDTH` context bits from the hart, the packets carry `DBG_TRACE_CONTEXT_BITS`; with 0, the encoder leaves the context out.

## 3. Records

### 3.1. Instructions

| Field of `rhti_instr_t` | Specification signal | Content |
| :--- | :--- | :--- |
| `iretire` | `iretire` | An instruction retires in the cycle. |
| `ilastsize` | `ilastsize` | `0` for 16 bits, `1` for 32 bits. |
| `itype` | `itype` | Instruction type. |
| `iaddr` | `iaddr` | Address of the instruction, or of the one that raised the exception. |
| `priv` | `priv` | U or M mode. |
| `cause` | `cause` | Cause, with an exception or interrupt `itype`. |
| `tval` | `tval` | Trap value, with an exception `itype`. |
| `ctx` | `context` | Context. The name differs because `context` is reserved in VHDL. |
| `ctype` | `ctype` | How to report the context. |
| `timestamp` | `time` | Hart time, in the low bits. |
| `sijump` | `sijump` | Jump inferable from the previous instruction. |
| `trigger` | `trigger[2:0]` | Start, stop, and notify, from trigger actions 2, 3, and 4. |
| `trcstate` | `trcstate` | Inhibit for debug, security, or unbounded wait. |

`ECALL` and `EBREAK` do not retire: they are reported as an exception with `iretire` at `0`. `trcstate` supersedes the specification's `halted`, and the `stall` signal, from the encoder to the hart, is a single bit of its own.

### 3.2. Data

| Field of `rhti_data_t` | Content |
| :--- | :--- |
| `dretire` | A data access happens in the cycle. |
| `dtype` | Load, store, CSR, or atomic. |
| `daddr` | Byte address, or the CSR number. |
| `dsize` | The access has $2^{\mathrm{dsize}}$ bytes. |
| `data` | Value or operand in `XLEN - 1 downto 0`; loaded data of a CSR or atomic access in the high half. |

A multi-access instruction, such as those of `Zcmp` and the pairs of `Zilsd` and `Zclsd`, retires only once and reports one access at a time, with its own `dtype`. In those cycles `dretire` rises with `iretire` at `0`, and the fields of the instruction record are valid.

## 4. Relation with RVFI

The core's retired instruction record (`RVFI`) and the `RHTI` have separate parameters. `DBG_TRACE`, from `config_pkg`, turns on only the trace encoder and the `RHTI`. `RVFI` is turned on by a generic of the core entity, for verification. The reasons are:

1. The formal proofs and the tests use `RVFI` without an encoder, a sink, or the dependencies of `DBG_TRACE`.
2. With `DBG_TRACE`, synthesis does not pay for the `RVFI` wires, which carry register and memory values.
3. Comparing the `RHTI` with `RVFI` needs both turned on independently.
4. VHDL is case-insensitive: a generic named `dbg_trace` hides the constant `DBG_TRACE` inside the entity. The core generic needs another name, such as `rvfi_trace`.

## 5. Where it is used

| Repository | Use |
| :--- | :--- |
| `Core` | The core produces the records and the encoders consume them. |

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../LICENSE).
