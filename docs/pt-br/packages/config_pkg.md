# config_pkg

🌐 [Português](../../pt-br/packages/config_pkg.md) · [English](../../en/packages/config_pkg.md)

## 1. Finalidade

Pacote de constantes de elaboração que espelha, em VHDL, a configuração que o `platform.yaml` escolhe: a base da ISA, a largura do endereço físico, as extensões, as caches e o mapa de memória em bytes. Todo módulo lê as constantes e usa `generate` sobre elas, de modo que extensão desligada não gera lógica. Os tipos `word_st`, `reg_st`, `addr_st` e `map_addr_st` do pacote são os tipos de dado, de índice de registrador e de endereço de todos os módulos.

O Common-Components traz o pacote com os valores padrão (RV32I com Zicclsm, endereço de 32 bits), que os testes dos módulos usam. O topo de uma plataforma e as provas formais trocam este arquivo, na lista de fontes, por uma versão gerada com o mesmo nome de unidade e as mesmas constantes. O pacote não é genérico porque o Quartus Prime Lite recusa pacote genérico.

Os prefixos a seguir marcam o que uma constante liga.

| Prefixo | O que liga |
| :--- | :--- |
| `RV` | Base da ISA |
| `ISA_` | Extensão da ISA |
| `PRIV_` | Recurso da arquitetura privilegiada |
| `MEM_` | Sistema de memória |
| `MUL_` | Circuito do multiplicador |
| `DIV_` | Circuito do divisor |
| `DBG_` | Depuração e trace |
| `CAP_` | Valor derivado de outras constantes, que ninguém escolhe |

Ficam sem esses prefixos as larguras (`ADDR_BITS`, `XLEN`, `REG_BITS` e `NUM_REGS`) e o mapa de memória.

## 2. Parâmetros

Cada parâmetro é uma constante do pacote. A coluna do valor traz o padrão deste repositório.

### 2.1. Base e largura

| Constante | Tipo | Padrão | Faixa | Significado |
| :--- | :--- | :--- | :--- | :--- |
| `RV64` | `boolean` | `false` | | Base de 64 bits (RV64) quando verdadeiro, de 32 bits (RV32) quando falso |
| `RVE` | `boolean` | `false` | | Base E, com 16 registradores, quando verdadeiro; base I, com 32, quando falso |
| `ADDR_BITS` | `natural` | `XLEN` | o que o mapa precisa, até `XLEN` | Largura do endereço físico, em bits |
| `XLEN` | `natural` | 32 | 32 ou 64 | Largura da palavra de dados, do PC lógico e dos registradores, derivada de `RV64` |
| `REG_BITS` | `natural` | 5 | 4 ou 5 | Largura do índice de registrador, derivada de `RVE` |
| `NUM_REGS` | `natural` | 32 | 16 ou 32 | Número de registradores de uso geral, $2^{REG\_BITS}$ |

$$XLEN = \begin{cases} 64 & RV64 \\ 32 & \text{caso contrário} \end{cases} \qquad REG\_BITS = \begin{cases} 4 & RVE \\ 5 & \text{caso contrário} \end{cases}$$

O núcleo não tem MMU nem paginação: o endereço de um acesso é a soma de um registrador com um imediato, calculada em `XLEN` bits. O barramento físico pode ser menor que `XLEN`, e por isso `ADDR_BITS` vai até `XLEN`, sem mínimo fixo: o mapa de memória precisa caber em $2^{ADDR\_BITS}$ bytes, e um endereço físico de 40 bits só existe na base de 64 bits. Um acesso acima de `ADDR_BITS` não pertence a região nenhuma e nunca é cortado para um endereço que existe. No mapa escrito à mão, cada base e cada fim passam por `resize_exact`, do `utils_pkg`, que interrompe a elaboração quando o valor não cabe.

`ISA_PROFILE` recebe o nome de um perfil RISC-V, `RVI20U32`, `MC100-32` ou `MC200-32` (todos RV32 com a base I). O `RVI20U32` só obriga a base I, e M, C, Zifencei, Zicntr e Zihpm são opcionais nele; o `MC100-32` e o `MC200-32` obrigam as extensões da tabela de extensões. Com o nome declarado, `check_config` falha na elaboração quando falta um item que o perfil obriga, com o nome do item, e também quando o nome é desconhecido. Vazio, o padrão, não confere perfil.

### 2.2. Subtipos

| Subtipo | Definição | Descrição |
| :--- | :--- | :--- |
| `word_st` | `std_logic_vector(XLEN-1 downto 0)` | Palavra de dados |
| `reg_st` | `std_logic_vector(REG_BITS-1 downto 0)` | Índice de registrador |
| `addr_st` | `std_logic_vector(ADDR_BITS-1 downto 0)` | Endereço físico |
| `map_addr_st` | `unsigned(ADDR_BITS downto 0)` | Endereço de mapa em bytes, com um bit a mais para representar o fim exclusivo $2^{ADDR\_BITS}$ |

### 2.3. Extensões e opções do núcleo

Todas são `boolean`. O valor padrão é verdadeiro em `ISA_ZICCLSM` e falso nas demais.

| Constante | Significado | Exige |
| :--- | :--- | :--- |
| `ISA_M` | Multiplicação e divisão | `ISA_ZMMUL` |
| `ISA_ZMMUL` | Multiplicação, contida em M | |
| `ISA_ZICSR` | Zicsr e tratamento de exceções do modo máquina | |
| `ISA_ZICNTR` | Contadores `mcycle`, `minstret` e `time` | `ISA_ZICSR` |
| `ISA_ZIHPM` | Contadores de eventos | `ISA_ZICSR` |
| `ISA_ZIMOP` | `mop.r.n` e `mop.rr.n` | |
| `ISA_ZICOND` | `czero.eqz` e `czero.nez` | |
| `ISA_ZIHINTNTL` | Dicas `ntl.*` | |
| `ISA_ZIHINTPAUSE` | Dica `pause` | |
| `ISA_ZIFENCEI` | `fence.i` | |
| `ISA_ZICCLSM` | Acesso desalinhado à memória principal em hardware | |
| `ISA_SSCOFPMF` | Estouro de contador de eventos | `ISA_ZIHPM` e `PRIV_M_INTERRUPTS` |
| `PRIV_M_INTERRUPTS` | Interrupções de máquina (`mip` e `mie`) | `ISA_ZICSR` |
| `PRIV_ACCESS_FAULTS` | Falhas de acesso (causas 1, 5 e 7) fora do mapa válido | `ISA_ZICSR` |

O pacote não liga a extensão exigida sozinho. Quem o escreve liga as duas, e `check_config` falha na elaboração quando falta uma.

As declarações das extensões, os trechos delas no `isa_string` e os `assert` de dependência ficam entre os marcadores `extensions:begin` e `extensions:end` e saem da tabela de extensões do `riscv-tools`. Para mudar um deles, edite a tabela no repositório `Tools` e rode `riscv-tools --root . extensions --write`. O `make check` falha quando o pacote está desatualizado.

### 2.4. Sistema de memória

O acesso a uma região segue a própria região: a `BOOT_MEMORY` é sempre direta, a memória de instruções e a de dados são diretas ou pelo barramento conforme `MEM_INSTR_ON_BUS` e `MEM_DATA_ON_BUS`, e todo o resto vai pelo barramento. A região só escolhe a cache.

| Constante | Tipo | Padrão | Significado | Exige |
| :--- | :--- | :--- | :--- | :--- |
| `MEM_INSTR_ON_BUS` | `boolean` | `false` | A memória de instruções é alcançada pelo barramento (verdadeiro) ou pela porta direta do núcleo (falso) | |
| `MEM_DATA_ON_BUS` | `boolean` | `false` | A memória de dados é alcançada pelo barramento (verdadeiro) ou pela porta direta do núcleo (falso) | |
| `MEM_L1I` | `boolean` | `false` | Cache de instruções | `MEM_INSTR_ON_BUS` |
| `MEM_L1D` | `boolean` | `false` | Cache de dados | `MEM_DATA_ON_BUS` |
| `MEM_L1I_WINDOW_BITS` | `natural` | 26 | Largura em bits da janela de tag da cache de instruções, de 26 (64 MiB) a 29 (512 MiB), ou `ADDR_BITS` quando menor que 26 | |
| `MEM_L1D_WINDOW_BITS` | `natural` | 26 | Largura em bits da janela de tag da cache de dados, de 26 (64 MiB) a 29 (512 MiB), ou `ADDR_BITS` quando menor que 26 | |

A janela de tag é a região de endereços, alinhada a $2^{N}$ bytes, que a tag da cache cobre, e vale o mesmo para a cache de instruções e a de dados. Com a plataforma gerada pelo `Tools`, o valor é a menor largura de 26 a 29 em que as regiões de instruções e de dados cabem cada uma numa janela, e nunca passa de `ADDR_BITS`. Com `ADDR_BITS` de 26 ou mais, `check_config` aceita de 26 a 29; abaixo disso, aceita também o próprio `ADDR_BITS`.

### 2.5. Mapa de memória

Os endereços são `map_addr_st`, em bytes. O mapa é crescente e cabe no espaço de $2^{ADDR\_BITS}$ bytes.

| Constante | Tipo | Padrão | Significado |
| :--- | :--- | :--- | :--- |
| `BOOT_MEMORY_BITS` | `natural` | 12 | A `BOOT_MEMORY` ocupa $[0, 2^{BOOT\_MEMORY\_BITS})$ |
| `BOOT_MEMORY_BASE` | `map_addr_st` | `0` | Base da `BOOT_MEMORY`, sempre o endereço 0 |
| `BOOT_MEMORY_END` | `map_addr_st` | `0x1000` | Fim exclusivo da `BOOT_MEMORY`, $2^{BOOT\_MEMORY\_BITS}$ |
| `INSTR_BASE` | `map_addr_st` | `0x1000` | Base da memória de instruções, logo depois da `BOOT_MEMORY` |
| `INSTR_END` | `map_addr_st` | `0x8000` | Fim exclusivo da memória de instruções |
| `DATA_BASE` | `map_addr_st` | `0x8000` | Base da memória de dados |
| `DATA_END` | `map_addr_st` | `0x40000000` | Fim exclusivo da memória de dados |

### 2.6. Constantes compostas

| Constante | Definição |
| :--- | :--- |
| `CAP_COUNTERS` | `ISA_ZICNTR` ou `ISA_ZIHPM` |
| `CAP_B` | `ISA_ZBA`, `ISA_ZBB` e `ISA_ZBS`, o conjunto da letra B |

### 2.7. Manipulação de bits, instruções comprimidas e modo privilegiado

São `boolean` e falsas por padrão. A tabela de extensões do `riscv-tools` marca como `planned` as sem hardware (`ISA_ZILSD`, `ISA_ZCLSD`, `ISA_SMEPMP`, `ISA_SDTRIG` e `ISA_SDEXT`), e o Tools não as liga em nenhuma plataforma ou variante.

| Constante | Significado | Exige |
| :--- | :--- | :--- |
| `ISA_B` | Extensão B | `ISA_ZBA`, `ISA_ZBB` e `ISA_ZBS` |
| `ISA_ZBA` | Geração de endereços | |
| `ISA_ZBB` | Manipulação básica de bits | |
| `ISA_ZBS` | Instruções de um bit | |
| `ISA_ZBC` | Multiplicação sem transporte | `ISA_ZBKC` |
| `ISA_ZBKB` | Manipulação de bits para criptografia | |
| `ISA_ZBKC` | Multiplicação sem transporte para criptografia | |
| `ISA_ZBKX` | Permutação por tabela | |
| `ISA_ZCA` | Instruções comprimidas de inteiros | |
| `ISA_ZCB` | Mais instruções comprimidas | `ISA_ZCA` |
| `ISA_ZCMP` | `push`, `pop` e movimentos em par | `ISA_ZCA` |
| `ISA_ZCMT` | Salto por tabela | `ISA_ZCA` e `ISA_ZICSR` |
| `ISA_ZCMOP` | Operações reservadas comprimidas | `ISA_ZCA` |
| `ISA_ZCE` | Grupo Zce | `ISA_ZCA`, `ISA_ZCB`, `ISA_ZCMP` e `ISA_ZCMT` |
| `ISA_C` | Extensão C, outro nome do Zca | `ISA_ZCA` |
| `ISA_ZILSD` | Carga e escrita de pares de 32 bits | `RV64` falso |
| `ISA_ZCLSD` | Carga e escrita de pares comprimidas | `ISA_ZILSD`, `ISA_ZCA` e `RV64` falso |
| `ISA_ZTSO` | Ordem de memória *total store ordering* | |
| `ISA_U` | Modo usuário | `ISA_ZICSR` |
| `ISA_SMEPMP` | PMP que também restringe o modo máquina | `PRIV_PMP_ENTRIES` maior que 0 |
| `ISA_SDEXT` | Modo de depuração: parada, passo a passo e CSRs de depuração | `ISA_ZICSR` |
| `ISA_SDTRIG` | Gatilhos de depuração | `ISA_ZICSR` e `DBG_TRIGGERS` maior que 0 |
| `ISA_SMRNMI` | Interrupções não mascaráveis retomáveis | `ISA_ZICSR` |

### 2.8. Parâmetros de circuito e de tamanho

A tabela marca todos como `planned`, e o `--set` do Tools não os aceita.

| Constante | Valores | Padrão | Significado | Um valor diferente do padrão exige |
| :--- | :--- | :--- | :--- | :--- |
| `MUL_IMPL` | `FPGA_DSP`, `ASIC_ITER`, `ASIC_TREE`, `ASIC_SYNTH` | `FPGA_DSP` | Circuito do multiplicador | |
| `MUL_RADIX` | 2, 4 | 2 | Base do recodificador Booth | `MUL_IMPL` em `ASIC_ITER` ou `ASIC_TREE` |
| `MUL_STAGES` | 1 a 4 | 2 | Estágios de pipeline do multiplicador | `MUL_IMPL` em `ASIC_TREE` ou `ASIC_SYNTH` |
| `DIV_IMPL` | `ITER` | `ITER` | Circuito do divisor | |
| `DIV_RADIX` | 2, 4 | 2 | Base do divisor | |
| `PRIV_PMP_ENTRIES` | 0, 16, 64 | 0 | Entradas de PMP | `ISA_ZICSR` |

### 2.9. Parâmetros de depuração e trace

A tabela marca todos como `planned`, e o Tools não os aceita em nenhuma plataforma nem variante. A coluna de exigência vale para um valor diferente do padrão.

| Constante | Valores | Padrão | Significado | Exige |
| :--- | :--- | :--- | :--- | :--- |
| `DBG_MODULE` | `false`, `true` | `false` | Debug Module | `ISA_SDEXT` |
| `DBG_JTAG` | `NONE`, `PINS`, `VIRTUAL` | `NONE` | Transporte JTAG | `DBG_MODULE` |
| `DBG_TRIGGERS` | 0 a 8 | 0 | Gatilhos `mcontrol6` | `ISA_SDTRIG` |
| `DBG_TRACE` | `false`, `true` | `false` | Codificador de trace |  |
| `DBG_TRACE_FORMAT` | `ETRACE`, `NTRACE` | `ETRACE` | Formato do trace | `DBG_TRACE` |
| `DBG_TRACE_SINK` | `RAM`, `SMEM`, `PIB`, `ATB` | `RAM` | Destino; o `check_config` recusa `SMEM` | `DBG_TRACE`; `PIB` com largura 0 é o modo serial |
| `DBG_TRACE_RAM_KB` | 0 ou potência de 2 até 1024 | 4 | RAM de trace em KiB | `DBG_TRACE`; maior que 0 com destino `RAM` |
| `DBG_TRACE_RETURN_MODE` | `NONE`, `COUNTER`, `PARTIAL`, `FULL` | `NONE` | Retorno implícito | `DBG_TRACE` e `DBG_TRACE_RETURN_STACK` maior que 0 |
| `DBG_TRACE_RETURN_STACK` | 0 a 7 | 0 | Expoente da pilha ou contador de retorno | `DBG_TRACE` e `DBG_TRACE_RETURN_MODE` diferente de `NONE` quando maior que 0; até 5 com `NTRACE` e retorno implícito |
| `DBG_TRACE_BPRED_BITS` | 0 a 7 | 0 | Preditor de desvios | `DBG_TRACE` e `ETRACE` |
| `DBG_TRACE_JTC_BITS` | 0 a 7 | 0 | Cache de destinos de salto | `DBG_TRACE` e `ETRACE` |
| `DBG_TRACE_TIME_BITS` | 0, 16, 32, 48 | 0 | Carimbo de tempo | `DBG_TRACE` |
| `DBG_TRACE_CONTEXT_BITS` | 0, 32 | 0 | Largura do contexto nos pacotes da E-Trace; 0 omite o contexto | `DBG_TRACE` e `ETRACE` |
| `DBG_TRACE_DATA` | `false`, `true` | `false` | Trace de dados | `DBG_TRACE` e `ETRACE` |
| `DBG_TRACE_PIB_WIDTH` | 0, 1, 2, 4, 8, 16 | 0 | Largura da saída paralela | `DBG_TRACE`; 8 e 16 pedem `MICTOR38` |
| `DBG_TRACE_NTRACE_MODE` | `BTM`, `HTM`, `BOTH` | `BOTH` | Modos do N-Trace | `DBG_TRACE` e `NTRACE` |
| `DBG_TRACE_CONNECTOR` | `NONE`, `MIPI20`, `MICTOR38` | `NONE` | Conector de trace | `DBG_TRACE` |

## 3. Funções

| Função | Retorno | Descrição |
| :--- | :--- | :--- |
| `isa_string` | `string` | Nome da ISA configurada na ordem de nomenclatura da especificação (letras, extensões `Z` por categoria e depois em ordem alfabética, e então `S`), como `rv32im_zicclsm`. A extensão C aparece como `_zca` |
| `check_config` | `boolean` | Confere as dependências e as faixas abaixo, falha na elaboração com `severity failure` quando alguma não vale e devolve `true` |

A entidade de topo da cadeia chama `check_config` uma vez, no `generate` (`if check_config generate`), e imprime `isa_string` num `report`. A chamada não fica em constante do pacote, porque o GHDL avisa que a função é chamada antes de o corpo ser elaborado.

Condições que `check_config` exige.

| Condição | Mensagem de falha |
| :--- | :--- |
| `ISA_PROFILE` vazio ou com o nome de um perfil da seção 2.1 | `ISA_PROFILE desconhecido` |
| Com um perfil declarado, a configuração tem cada item dele | nome do perfil, `exige` e o item que falta |
| `ISA_M` implica `ISA_ZMMUL` | `M exige Zmmul` |
| `ISA_ZICNTR` ou `ISA_ZIHPM` implicam `ISA_ZICSR` | `Zicntr e Zihpm exigem Zicsr` |
| `PRIV_M_INTERRUPTS` implica `ISA_ZICSR` | `Interrupcoes exigem Zicsr` |
| `ISA_SSCOFPMF` implica `ISA_ZIHPM` e `PRIV_M_INTERRUPTS` | `Sscofpmf exige Zihpm e interrupcoes` |
| `PRIV_ACCESS_FAULTS` implica `ISA_ZICSR` | `Falhas de acesso exigem Zicsr` |
| `ISA_B` implica `ISA_ZBA`, `ISA_ZBB` e `ISA_ZBS` | `B exige Zba, Zbb e Zbs` |
| `ISA_ZBC` implica `ISA_ZBKC` | `Zbc exige Zbkc` |
| `ISA_ZCB`, `ISA_ZCMP`, `ISA_ZCMT` ou `ISA_ZCMOP` implicam `ISA_ZCA` | `Zcb, Zcmp, Zcmt e Zcmop exigem Zca` |
| `ISA_ZCMT` implica `ISA_ZICSR` | `Zcmt exige Zicsr` |
| `ISA_ZCE` implica `ISA_ZCA`, `ISA_ZCB`, `ISA_ZCMP` e `ISA_ZCMT` | `Zce exige Zca, Zcb, Zcmp e Zcmt` |
| `ISA_U` implica `ISA_ZICSR` | `Modo U exige Zicsr` |
| `ISA_SMRNMI` implica `ISA_ZICSR` | `Smrnmi exige Zicsr` |
| `ISA_C` implica `ISA_ZCA` | `C exige Zca` |
| `ISA_ZCLSD` implica `ISA_ZILSD` e `ISA_ZCA` | `Zclsd exige Zilsd e Zca` |
| `ISA_ZILSD` e `ISA_ZCLSD` implicam `RV64` falso | nome da constante seguido de `so existe em RV32` |
| `ISA_SMEPMP` implica `PRIV_PMP_ENTRIES` maior que 0 | `ISA_SMEPMP exige PRIV_PMP_ENTRIES maior que 0` |
| `ISA_SDEXT` implica `ISA_ZICSR` | `Sdext exige Zicsr` |
| `ISA_SDTRIG` implica `ISA_ZICSR` | `Sdtrig exige Zicsr` |
| Condições da última coluna da seção 2.9, e `ISA_SDTRIG` implica `DBG_TRIGGERS` maior que 0 | nome do parâmetro e o que ele exige |
| Com `PRIV_PMP_ENTRIES` maior que 0, $ADDR\_BITS$ até 34 em RV32 e 56 em RV64 | `ADDR_BITS acima do limite do PMP, 34 bits em RV32 e 56 em RV64` |
| `MUL_RADIX`, `MUL_STAGES`, `DIV_RADIX` e `PRIV_PMP_ENTRIES` dentro dos valores da seção 2.8 | nome do parâmetro seguido dos valores aceitos |
| `DBG_TRIGGERS`, `DBG_TRACE_RAM_KB`, `DBG_TRACE_RETURN_STACK`, `DBG_TRACE_BPRED_BITS`, `DBG_TRACE_JTC_BITS`, `DBG_TRACE_TIME_BITS`, `DBG_TRACE_CONTEXT_BITS` e `DBG_TRACE_PIB_WIDTH` dentro dos valores da seção 2.9 | nome do parâmetro seguido dos valores aceitos |
| `DBG_TRACE_SINK` diferente de `SMEM` | `DBG_TRACE_SINK ainda nao aceita SMEM` |
| Condições da última coluna da seção 2.8 | nome do parâmetro e o que ele exige |
| $ADDR\_BITS \le XLEN$ | `ADDR_BITS maior que XLEN` |
| `MEM_L1I_WINDOW_BITS` e `MEM_L1D_WINDOW_BITS` de 26 a 29, ou iguais a `ADDR_BITS` quando ele é menor que 26 | nome da constante seguido da faixa aceita |
| $BOOT\_MEMORY\_BITS < ADDR\_BITS$ | `BOOT_MEMORY_BITS deve ser menor que ADDR_BITS` |
| $BOOT\_MEMORY\_BASE = 0$ | `A BOOT_MEMORY deve comecar no endereco 0` |
| $BOOT\_MEMORY\_END \le INSTR\_BASE$ | `A memoria de instruções deve comecar depois da BOOT_MEMORY` |
| $INSTR\_BASE < INSTR\_END$ | `A memoria de instruções deve ter tamanho positivo` |
| $INSTR\_END \le DATA\_BASE$ | `A memoria de instruções deve terminar antes da memoria de dados` |
| $DATA\_BASE < DATA\_END$ | `A memoria de dados deve ter tamanho positivo` |
| $DATA\_END \le 2^{ADDR\_BITS}$ | `A memoria de dados deve caber no espaço de endereços fisico` |
| `MEM_L1I` implica `MEM_INSTR_ON_BUS` | `Cache de instruções exige MEM_INSTR_ON_BUS` |
| `MEM_L1D` implica `MEM_DATA_ON_BUS` | `Cache de dados exige MEM_DATA_ON_BUS` |

## 4. Verificação

O `config_pkg_tb` expõe as constantes como portas. O teste de entidade confere a configuração padrão, uma cópia do pacote com todas as chaves ligadas e, com cópias de uma constante alterada, que as condições de `check_config` sobre perfis, dependências entre extensões, faixas dos parâmetros, largura do endereço, ordem do mapa e caches interrompem a elaboração. A prova formal troca o arquivo na lista de fontes por variantes (`RV64` verdadeiro com `ADDR_BITS` 40, base E, e `ADDR_BITS` 14 com um mapa compacto), prova as relações de largura e de mapa em cada uma e confere que as configurações inválidas são recusadas.

## 5. Onde é usado

| Repositório | Arquivos |
| :--- | :--- |
| Core | módulos de `core/`, `shared/`, `trace/`, `I-E/` e `M/` e das pastas de extensão `Zicclsm/`, `Zicond/`, `Zicsr/`, `Zifencei/`, `Zihintntl/`, `Zihintpause/`, `Zihpm/` e `Zimop/` |
| Memory | módulos de `RAM/SoC/`, `ROM/SoC/`, `cache/SoC/` e `barramento/SoC/` |
| Peripherals | periféricos de `src/` e testbenches de `tests/vhdl/` |
| Insper-RISC-V | pacotes de mapa (`*_map_pkg.vhd`), topos de `src/` e testbenches de `tests/vhdl/`; cada plataforma traz o seu próprio `config_pkg.vhd` |
| Common-Components | `counter64.vhd`, `rhti_pkg.vhd`, `trace_stream_pkg.vhd`, `tests/vhdl/config_pkg_tb.vhd` e `tests/vhdl/trace_pkg_tb.vhd` |

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../LICENSE).
