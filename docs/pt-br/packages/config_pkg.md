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
| `CAP_` | Valor derivado de outras constantes, que ninguém escolhe |

Ficam sem esses prefixos as larguras (`ADDR_BITS`, `XLEN`, `REG_BITS` e `NUM_REGS`), `INSTR_ON_BUS`, `DATA_ON_BUS`, o mapa de memória e as constantes compostas `HAS_MULTIPLICATION` e `HAS_SSCOF`.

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

`ISA_PROFILE` recebe o nome de um perfil RISC-V, hoje `RVI20U32` (RV32 com a base I). Com o nome declarado, `check_isa` falha na elaboração quando falta um item do perfil, com o nome do item, e também quando o nome é desconhecido. Vazio, o padrão, não confere perfil.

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

O pacote não liga a extensão exigida sozinho. Quem o escreve liga as duas, e `check_isa` falha na elaboração quando falta uma.

As declarações das extensões, os trechos delas no `isa_string` e os `assert` de dependência ficam entre os marcadores `extensions:begin` e `extensions:end` e saem da tabela de extensões do `riscv-tools`. Para mudar um deles, edite a tabela no repositório `Tools` e rode `riscv-tools --root . extensions --write`. O `make check` falha quando o pacote está desatualizado.

### 2.4. Sistema de memória

O acesso a uma região segue a própria região: a `BOOT_MEMORY` é sempre direta, a memória de instruções e a de dados são diretas ou pelo barramento conforme `INSTR_ON_BUS` e `DATA_ON_BUS`, e todo o resto vai pelo barramento. A região só escolhe a cache.

| Constante | Tipo | Padrão | Significado | Exige |
| :--- | :--- | :--- | :--- | :--- |
| `INSTR_ON_BUS` | `boolean` | `false` | A memória de instruções é alcançada pelo barramento (verdadeiro) ou pela porta direta do núcleo (falso) | |
| `DATA_ON_BUS` | `boolean` | `false` | A memória de dados é alcançada pelo barramento (verdadeiro) ou pela porta direta do núcleo (falso) | |
| `MEM_L1I` | `boolean` | `false` | Cache de instruções | `INSTR_ON_BUS` |
| `MEM_L1D` | `boolean` | `false` | Cache de dados | `DATA_ON_BUS` |
| `I_CACHE_WINDOW_BITS` | `natural` | 12 | Largura em bits da janela de endereços da cache de instruções (12 = 4 KiB) | |
| `D_CACHE_WINDOW_BITS` | `natural` | 12 | Largura em bits da janela de endereços da cache de dados (12 = 4 KiB) | |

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
| `HAS_MULTIPLICATION` | `ISA_M` ou `ISA_ZMMUL` |
| `CAP_COUNTERS` | `ISA_ZICNTR` ou `ISA_ZIHPM` |
| `HAS_SSCOF` | `ISA_SSCOFPMF`, `ISA_ZIHPM` e `PRIV_M_INTERRUPTS` |

### 2.7. Alias

O pacote declara um segundo nome para parte das constantes, como `alias` do VHDL. Os dois nomes designam o mesmo objeto, então não podem divergir. O valor é escrito na declaração da constante, e um script que procure a declaração pelo alias não a encontra e precisa falhar.

| Alias | Constante |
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

## 3. Funções

| Função | Retorno | Descrição |
| :--- | :--- | :--- |
| `isa_string` | `string` | Nome da ISA configurada na ordem canônica das extensões, como `rv32im_zicclsm` |
| `check_isa` | `boolean` | Confere as dependências e as faixas abaixo, falha na elaboração com `severity failure` quando alguma não vale e devolve `true` |

A entidade de topo da cadeia chama `check_isa` uma vez, no `generate` (`if check_isa generate`), e imprime `isa_string` num `report`. A chamada não fica em constante do pacote, porque o GHDL avisa que a função é chamada antes de o corpo ser elaborado.

Condições que `check_isa` exige.

| Condição | Mensagem de falha |
| :--- | :--- |
| `ISA_M` implica `ISA_ZMMUL` | `M exige Zmmul` |
| `ISA_ZICNTR` ou `ISA_ZIHPM` implicam `ISA_ZICSR` | `Zicntr e Zihpm exigem Zicsr` |
| `PRIV_M_INTERRUPTS` implica `ISA_ZICSR` | `Interrupcoes exigem Zicsr` |
| `ISA_SSCOFPMF` implica `ISA_ZIHPM` e `PRIV_M_INTERRUPTS` | `Sscofpmf exige Zihpm e interrupcoes` |
| `PRIV_ACCESS_FAULTS` implica `ISA_ZICSR` | `Falhas de acesso exigem Zicsr` |
| $ADDR\_BITS \le XLEN$ | `ADDR_BITS maior que XLEN` |
| $BOOT\_MEMORY\_BITS < ADDR\_BITS$ | `BOOT_MEMORY_BITS deve ser menor que ADDR_BITS` |
| $BOOT\_MEMORY\_BASE = 0$ | `A BOOT_MEMORY deve comecar no endereco 0` |
| $BOOT\_MEMORY\_END \le INSTR\_BASE$ | `A memoria de instruções deve comecar depois da BOOT_MEMORY` |
| $INSTR\_BASE < INSTR\_END$ | `A memoria de instruções deve ter tamanho positivo` |
| $INSTR\_END \le DATA\_BASE$ | `A memoria de instruções deve terminar antes da memoria de dados` |
| $DATA\_BASE < DATA\_END$ | `A memoria de dados deve ter tamanho positivo` |
| $DATA\_END \le 2^{ADDR\_BITS}$ | `A memoria de dados deve caber no espaço de endereços fisico` |
| `MEM_L1I` implica `INSTR_ON_BUS` | `Cache de instruções exige INSTR_ON_BUS` |
| `MEM_L1D` implica `DATA_ON_BUS` | `Cache de dados exige DATA_ON_BUS` |

## 4. Verificação

O `config_pkg_tb` expõe as constantes como portas e confere, com uma asserção, que cada alias vale o mesmo que a constante. O teste de entidade confere a configuração padrão, uma cópia do pacote com todas as chaves ligadas e, com cópias de uma constante alterada, que as condições de `check_isa` sobre dependências entre extensões, largura do endereço, ordem do mapa e caches interrompem a elaboração. A prova formal troca o arquivo na lista de fontes por variantes (`RV64` verdadeiro com `ADDR_BITS` 40, e base E), prova as relações de largura e de mapa em cada uma e confere que as configurações inválidas são recusadas.

## 5. Onde é usado

| Repositório | Arquivos |
| :--- | :--- |
| Core | módulos de `core/`, `shared/`, `trace/`, `I-E/` e `M/` e das pastas de extensão `Zicclsm/`, `Zicond/`, `Zicsr/`, `Zifencei/`, `Zihintntl/`, `Zihintpause/`, `Zihpm/` e `Zimop/` |
| Memory | módulos de `RAM/SoC/`, `ROM/SoC/`, `cache/SoC/` e `barramento/SoC/` |
| Peripherals | periféricos de `src/` e testbenches de `tests/vhdl/` |
| Insper-RISC-V | pacotes de mapa (`*_map_pkg.vhd`), topos de `src/` e testbenches de `tests/vhdl/`; cada plataforma traz o seu próprio `config_pkg.vhd` |
| Common-Components | `counter64.vhd` e `tests/vhdl/config_pkg_tb.vhd` |

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../LICENSE).
