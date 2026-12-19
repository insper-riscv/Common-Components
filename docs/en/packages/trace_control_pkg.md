# trace_control_pkg

🌐 [Português](../../pt-br/packages/trace_control_pkg.md) · [English](../../en/packages/trace_control_pkg.md)

## 1. Purpose

Register map of the *RISC-V Trace Control Interface* 1.0: offsets, bit positions, and field values. The map is the same for E-Trace and N-Trace.

## 2. Components

Each component takes a 4 KiB block of 32-bit registers, with control at `0x000` and implementation at `0x004`.

| Component | Type in `tr??Impl` | Constant prefix | Repository |
| :--- | :--- | :--- | :--- |
| Encoder | `0x1` | `TR_TE_`, `TR_TS_` | `Core` |
| Funnel | `0x8` | `TR_FUNNEL_` | `Peripherals` |
| RAM sink | `0x9` | `TR_RAM_` | `Peripherals` |
| `PIB` | `0xA` | `TR_PIB_` | `Peripherals` |
| `ATB` bridge | `0xE` | `TR_ATB_` | `Peripherals` |

The activate, enable, and empty bits (`TR_CONTROL_ACTIVE_BIT`, `TR_CONTROL_ENABLE_BIT`, `TR_CONTROL_EMPTY_BIT`) are the same in all of them. The function `tr_impl_value` builds the version 1.0 `tr??Impl` value for a component type.

## 3. Constant names

| Suffix | Meaning |
| :--- | :--- |
| none | Register offset, in bytes |
| `_BIT` | Position of a one-bit field |
| `_LSB` and `_MSB` | Bounds of a multi-bit field |

Field values (`TR_INST_MODE_`, `TR_SYNC_`, `TR_FORMAT_`, `TR_TS_MODE_`, `TR_PIB_MODE_`, `TR_COMPRESS_`, and `TR_ACTION_`) have the width of the field. The position in `dbg_trace_format_t` and `dbg_trace_return_mode_t`, from `config_pkg`, is the value of the matching field.

E-Trace fixes the instruction trace mode at 6 (`TR_INST_MODE_HISTORY`). N-Trace uses 3 for `BTM` and 6 for `HTM`.

Filters and comparators have only the base and the stride, because their fields are internal to the encoder.

## 4. Where it is used

| Repository | Use |
| :--- | :--- |
| `Core` | Encoder registers and trigger actions. |
| `Peripherals` | Funnel and sink registers. |

The trace software of the `Tools` repository uses the same offsets.

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../LICENSE).
