# rhti_pkg

🌐 [Português](../../pt-br/packages/rhti_pkg.md) · [English](../../en/packages/rhti_pkg.md)

## 1. Finalidade

Larguras, codificações e registros dos sinais que o hart entrega ao codificador de trace, conforme a *RISC-V Hart to Trace Encoder Interface* (`RHTI`) 1.0. A E-Trace e a N-Trace usam a mesma interface.

## 2. Parâmetros da interface

O hart retira uma instrução por ciclo. Há um só bloco por ciclo e um só acesso a dados, na forma unificada.

| Parâmetro da norma | Constante | Valor |
| :--- | :--- | :--- |
| `itype_width_p` | `RHTI_ITYPE_WIDTH` | 4 |
| `iaddress_width_p` | `XLEN` do `config_pkg` | 32 ou 64 |
| `iaddress_lsb_p` | `RHTI_IADDR_LSB` | 1 com `ISA_ZCA`, 2 sem |
| `ecause_width_p` | `RHTI_ECAUSE_WIDTH` | 5 |
| `privilege_width_p` | `RHTI_PRIV_WIDTH` | 2 |
| `context_width_p` | `RHTI_CONTEXT_WIDTH` | 32 |
| `ctype_width_p` | `RHTI_CTYPE_WIDTH` | 2 |
| `time_width_p` máximo | `RHTI_TIME_WIDTH` | 48 |
| `dtype_width_p` | `RHTI_DTYPE_WIDTH` | 4 |
| `dsize_width_p` | `RHTI_DSIZE_WIDTH` | 2 |
| `data_width_p` da interface | `RHTI_DATA_WIDTH` | $2 \times \mathrm{XLEN}$ |

O `itype` de 4 bits separa chamada, retorno e troca de corrotina, o que o retorno implícito exige. Os dados dos pacotes `te_data` têm `XLEN` bits; a largura dobrada é só da interface, que leva o operando e o dado lido de um CSR ou de uma atômica no mesmo ciclo. Dos `RHTI_CONTEXT_WIDTH` bits de contexto do hart, os pacotes levam `DBG_TRACE_CONTEXT_BITS`; com 0, o codificador omite o contexto.

## 3. Registros

### 3.1. Instruções

| Campo de `rhti_instr_t` | Sinal da norma | Conteúdo |
| :--- | :--- | :--- |
| `iretire` | `iretire` | Há instrução retirada no ciclo. |
| `ilastsize` | `ilastsize` | `0` para 16 bits, `1` para 32 bits. |
| `itype` | `itype` | Tipo da instrução. |
| `iaddr` | `iaddr` | Endereço da instrução, ou da que causou a exceção. |
| `priv` | `priv` | Modo U ou M. |
| `cause` | `cause` | Causa, com `itype` de exceção ou interrupção. |
| `tval` | `tval` | Valor do trap, com `itype` de exceção. |
| `ctx` | `context` | Contexto. O nome muda porque `context` é reservado em VHDL. |
| `ctype` | `ctype` | Forma de reportar o contexto. |
| `timestamp` | `time` | Tempo do hart, nos bits baixos. |
| `sijump` | `sijump` | Salto inferível pela instrução anterior. |
| `trigger` | `trigger[2:0]` | Início, fim e notificação, das ações 2, 3 e 4 dos gatilhos. |
| `trcstate` | `trcstate` | Inibição por depuração, segurança ou espera sem limite. |

O `ECALL` e o `EBREAK` não retiram: saem como exceção com `iretire` em `0`. O `halted` da norma é substituído por `trcstate`, e o sinal `stall`, do codificador para o hart, é um bit solto.

### 3.2. Dados

| Campo de `rhti_data_t` | Conteúdo |
| :--- | :--- |
| `dretire` | Há acesso a dados no ciclo. |
| `dtype` | Load, store, CSR ou atômica. |
| `daddr` | Endereço em bytes, ou o número do CSR. |
| `dsize` | O acesso tem $2^{\mathrm{dsize}}$ bytes. |
| `data` | Valor ou operando em `XLEN - 1 downto 0`; dado lido de CSR ou atômica na metade alta. |

Uma instrução de vários acessos, como as do `Zcmp` e os pares de `Zilsd` e `Zclsd`, é retirada uma só vez e reporta um acesso por vez, com `dtype` próprio. Nesses ciclos `dretire` sobe com `iretire` em `0`, e os campos do registro de instruções valem.

## 4. Relação com o RVFI

O registro de instruções retiradas do núcleo (`RVFI`) e a `RHTI` têm parâmetros separados. `DBG_TRACE`, do `config_pkg`, liga só o codificador de trace e a `RHTI`. O `RVFI` é ligado por um generic da entidade do núcleo, para a verificação. Os motivos são:

1. As provas formais e os testes usam o `RVFI` sem codificador, sem destino e sem as dependências de `DBG_TRACE`.
2. Com `DBG_TRACE`, a síntese não paga os fios do `RVFI`, que carregam valores de registradores e de memória.
3. A comparação entre a `RHTI` e o `RVFI` precisa dos dois ligados de forma independente.
4. VHDL não diferencia maiúsculas: um generic `dbg_trace` esconde a constante `DBG_TRACE` dentro da entidade. O generic do núcleo precisa de outro nome, como `rvfi_trace`.

## 5. Onde é usado

| Repositório | Uso |
| :--- | :--- |
| `Core` | O núcleo produz os registros e os codificadores os consomem. |

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../LICENSE).
