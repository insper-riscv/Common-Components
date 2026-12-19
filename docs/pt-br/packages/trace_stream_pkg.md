# trace_stream_pkg

🌐 [Português](../../pt-br/packages/trace_stream_pkg.md) · [English](../../en/packages/trace_stream_pkg.md)

## 1. Finalidade

Registro do fluxo que leva o trace do codificador ao funil, ao destino em RAM, ao `PIB` e à ponte `ATB`, e as constantes de enquadramento que esses blocos conhecem. O conteúdo dos pacotes `te_inst` e das mensagens é do codificador.

## 2. Fluxo

| Campo de `trace_stream_t` | Conteúdo |
| :--- | :--- |
| `valid` | A transferência é válida. |
| `last` | É a última do pacote ou da mensagem. |
| `bytes` | Bytes válidos menos um. |
| `data` | Quatro bytes, o primeiro em `data(7 downto 0)`. |

O consumidor responde com um sinal `ready` no sentido contrário. As regras são:

1. O produtor mantém o registro até `ready` subir.
2. Cada pacote ou mensagem começa no byte 0, e só a última transferência pode ser parcial.
3. Um pacote começado não é intercalado com outro, então o funil troca de entrada só depois de `last`.

O identificador da fonte vai dentro do pacote (`srcID`) ou da mensagem (`SRC`), sem sinal lateral. Um funil de várias entradas usa `trace_stream_array_t`.

## 3. Enquadramento

### 3.1. Envelope da E-Trace

| Bits do cabeçalho | Campo | Constantes |
| :--- | :--- | :--- |
| 4 a 0 | `length` | `TRACE_ENCAP_LENGTH_WIDTH`, carga até `TRACE_ENCAP_MAX_PAYLOAD` |
| 6 e 5 | `flow` | `TRACE_ENCAP_FLOW_LSB`, `TRACE_ENCAP_FLOW_MSB` |
| 7 | `extend` | `TRACE_ENCAP_EXTEND_BIT` |

O pacote nulo de ociosidade é `0x00` e o de alinhamento é `0x80`. O campo `type` da carga tem 1 bit com `DBG_TRACE_DATA` (`0` instrução, `1` dado) e nenhum sem ele. Uma sequência de sincronização tem $31 + T + S$ pacotes de ociosidade e um de alinhamento, com $T$ bytes de tempo no cabeçalho e $S$ bytes inteiros de `srcID`; `trace_sync_nulls` devolve essa contagem.

### 3.2. Mensagens da N-Trace

Cada byte leva o `MSEO` nos bits 1 e 0 e 6 bits de `MDO`.

| `MSEO` | Sentido |
| :--- | :--- |
| `00` | Início ou meio de um campo |
| `01` | Fim de um campo de tamanho variável |
| `10` | Reservado |
| `11` | Fim da mensagem |

A ociosidade é o byte `0xFF`, e uma mensagem padrão tem até 38 bytes.

A função `trace_idle_byte` devolve o byte de ociosidade do protocolo, com que um destino completa a última palavra.

## 4. Onde é usado

| Repositório | Uso |
| :--- | :--- |
| `Core` | O codificador é a origem do fluxo. |
| `Peripherals` | Funil, destino em RAM, `PIB` e ponte `ATB`. |

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../LICENSE).
