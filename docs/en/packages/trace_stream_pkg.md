# trace_stream_pkg

🌐 [Português](../../pt-br/packages/trace_stream_pkg.md) · [English](../../en/packages/trace_stream_pkg.md)

## 1. Purpose

Record of the stream that carries the trace from the encoder to the funnel, the RAM sink, the `PIB`, and the `ATB` bridge, and the framing constants those blocks know. The content of `te_inst` packets and of messages belongs to the encoder.

## 2. Stream

| Field of `trace_stream_t` | Content |
| :--- | :--- |
| `valid` | The transfer is valid. |
| `last` | It is the last one of the packet or message. |
| `bytes` | Valid bytes minus one. |
| `data` | Four bytes, the first one in `data(7 downto 0)`. |

The consumer answers with a `ready` signal in the opposite direction. The rules are:

1. The producer holds the record until `ready` rises.
2. Each packet or message starts at byte 0, and only the last transfer may be partial.
3. A started packet is never interleaved with another, so the funnel switches inputs only after `last`.

The source identifier travels inside the packet (`srcID`) or message (`SRC`), with no sideband signal. A funnel with several inputs uses `trace_stream_array_t`.

## 3. Framing

### 3.1. E-Trace encapsulation

| Header bits | Field | Constants |
| :--- | :--- | :--- |
| 4 to 0 | `length` | `TRACE_ENCAP_LENGTH_WIDTH`, payload up to `TRACE_ENCAP_MAX_PAYLOAD` |
| 6 and 5 | `flow` | `TRACE_ENCAP_FLOW_LSB`, `TRACE_ENCAP_FLOW_MSB` |
| 7 | `extend` | `TRACE_ENCAP_EXTEND_BIT` |

The idle null packet is `0x00` and the alignment one is `0x80`. The payload `type` field has 1 bit with `DBG_TRACE_DATA` (`0` instruction, `1` data) and none without it. A synchronization sequence has $31 + T + S$ idle packets and one alignment packet, with $T$ timestamp bytes in the header and $S$ whole `srcID` bytes; `trace_sync_nulls` returns that count.

### 3.2. N-Trace messages

Each byte carries `MSEO` in bits 1 and 0 and 6 bits of `MDO`.

| `MSEO` | Meaning |
| :--- | :--- |
| `00` | Start or middle of a field |
| `01` | End of a variable-length field |
| `10` | Reserved |
| `11` | End of message |

Idle is the byte `0xFF`, and a standard message has up to 38 bytes.

The function `trace_idle_byte` returns the idle byte of the protocol, which a sink uses to complete the last word.

## 4. Where it is used

| Repository | Use |
| :--- | :--- |
| `Core` | The encoder is the source of the stream. |
| `Peripherals` | Funnel, RAM sink, `PIB`, and `ATB` bridge. |

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../LICENSE).
