# trace_control_pkg

🌐 [Português](../../pt-br/packages/trace_control_pkg.md) · [English](../../en/packages/trace_control_pkg.md)

## 1. Finalidade

Mapa de registradores da *RISC-V Trace Control Interface* 1.0: deslocamentos, posições de bit e valores dos campos. O mapa é o mesmo para a E-Trace e a N-Trace.

## 2. Componentes

Cada componente ocupa um bloco de 4 KiB de registradores de 32 bits, com o controle em `0x000` e a implementação em `0x004`.

| Componente | Tipo em `tr??Impl` | Prefixo das constantes | Repositório |
| :--- | :--- | :--- | :--- |
| Codificador | `0x1` | `TR_TE_`, `TR_TS_` | `Core` |
| Funil | `0x8` | `TR_FUNNEL_` | `Peripherals` |
| Destino em RAM | `0x9` | `TR_RAM_` | `Peripherals` |
| `PIB` | `0xA` | `TR_PIB_` | `Peripherals` |
| Ponte `ATB` | `0xE` | `TR_ATB_` | `Peripherals` |

Os bits de ativar, habilitar e vazio (`TR_CONTROL_ACTIVE_BIT`, `TR_CONTROL_ENABLE_BIT`, `TR_CONTROL_EMPTY_BIT`) são os mesmos em todos. A função `tr_impl_value` monta o valor de `tr??Impl` da versão 1.0 para um tipo de componente.

## 3. Nomes das constantes

| Sufixo | Sentido |
| :--- | :--- |
| nenhum | Deslocamento do registrador, em bytes |
| `_BIT` | Posição de um campo de um bit |
| `_LSB` e `_MSB` | Limites de um campo de vários bits |

Os valores de campo (`TR_INST_MODE_`, `TR_SYNC_`, `TR_FORMAT_`, `TR_TS_MODE_`, `TR_PIB_MODE_`, `TR_COMPRESS_` e `TR_ACTION_`) têm a largura do campo. A posição em `dbg_trace_format_t` e em `dbg_trace_return_mode_t`, do `config_pkg`, é o valor do campo correspondente.

A E-Trace fixa o modo de trace de instruções em 6 (`TR_INST_MODE_HISTORY`). A N-Trace usa 3 para `BTM` e 6 para `HTM`.

Os filtros e comparadores têm só a base e o passo, porque os seus campos são internos ao codificador.

## 4. Onde é usado

| Repositório | Uso |
| :--- | :--- |
| `Core` | Registradores do codificador e ações de gatilho. |
| `Peripherals` | Registradores do funil e dos destinos. |

O software de trace do repositório `Tools` usa os mesmos deslocamentos.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../LICENSE).
