# utils_pkg

🌐 [Português](../../pt-br/packages/utils_pkg.md) · [English](../../en/packages/utils_pkg.md)

## 1. Finalidade

Pacote de tipos e funções combinacionais auxiliares, resolvidas em tempo de elaboração ou como lógica sem estado.

## 2. Declarações

| Declaração | Tipo | Descrição |
| :--- | :--- | :--- |
| `word_array_t` | tipo | Matriz não restrita de vetores `std_logic_vector`, usada como conjunto de palavras. |
| `equals(a, b)` | função | Retorna `'1'` quando `a` e `b` são iguais bit a bit. |
| `not_equals(a, b)` | função | Retorna `'1'` quando `a` e `b` diferem em ao menos um bit. |
| `is_equal_dynamic(l, r)` | função | Igualdade bit a bit por redução E em árvore. |
| `reverse_vector(l)` | função | Devolve `l` com a ordem dos bits invertida. |
| `reduce_or(l)` | função | Redução OU em árvore, de profundidade $O(\log n)$. |
| `reduce_and(l)` | função | Redução E em árvore, de profundidade $O(\log n)$. |
| `log2_ceil(arg)` | função | Menor $n$ natural com $2^{n} \ge arg$. |
| `is_power_of_two(arg)` | função | Verdadeiro quando `arg` é potência de dois. Zero não é. |
| `log2_exact(arg)` | função | Devolve $n$ com $2^{n} = arg$ e aborta a elaboração com `severity failure` quando `arg` não é potência de dois. |
| `to_sl(b)` | função | Converte a condição booleana `b` em `std_logic`: `'1'` quando verdadeira e `'0'` quando falsa. |
| `pick(cond, a, b)` | função | Devolve `a` quando a condição `cond` é verdadeira e `b` caso contrário, para `natural` e para `boolean`. |
| `resize_exact(value, width)` | função | Ajusta um `unsigned` para `width` bits e aborta a elaboração com `severity failure` quando um bit em 1 ficaria de fora. |

## 3. Comportamento

Os vetores de `equals` e `not_equals` são lidos posição a posição a partir do bit menos significativo e têm de ter a mesma largura. Larguras diferentes falham com `severity failure`.

$$\mathrm{equals}(a, b) = \bigwedge_{i} (a_i \odot b_i), \qquad \mathrm{not\_equals}(a, b) = \bigvee_{i} (a_i \oplus b_i)$$

A função `is_equal_dynamic` calcula $\mathrm{reduce\_and}(l \odot r)$. As reduções dividem o vetor ao meio em $m = \lfloor (\mathrm{high} + \mathrm{low}) / 2 \rfloor$ e combinam as duas metades, o que dá uma árvore com $\lceil \log_2 n \rceil$ níveis de portas, em vez da cadeia linear da biblioteca IEEE. Um vetor de um bit devolve o próprio bit, e um vetor vazio devolve o elemento neutro, `'0'` em `reduce_or` e `'1'` em `reduce_and`.

A inversão de ordem satisfaz $\mathrm{result}[i] = l[\mathrm{high} + \mathrm{low} - i]$.

As funções de largura valem, para `arg` positivo,

$$\mathrm{log2\_ceil}(arg) = \min \{ n \in \mathbb{N} \mid 2^{n} \ge arg \}, \qquad \mathrm{is\_power\_of\_two}(arg) \iff arg \ne 0 \wedge 2^{\mathrm{log2\_ceil}(arg)} = arg$$

e `log2_exact` devolve $\mathrm{log2\_ceil}(arg)$ depois de conferir a condição de potência de dois. Assim, `log2_ceil(1)` vale 0 e `log2_exact(6)` falha.

A função `to_sl` devolve `'1'` quando a condição é verdadeira e `'0'` quando é falsa, o que permite usar uma comparação como bit em uma expressão de `std_logic`.

A função `pick` escolhe entre dois valores de mesmo tipo conforme a condição, o que permite definir uma constante de elaboração sem `if generate`. Os usos de cada sobrecarga são `natural` para larguras e endereços e `boolean` para parâmetros lógicos.

## 4. Onde é usado

| Repositório | Arquivos |
| :--- | :--- |
| Core | `word_array_t` em `shared/reg_file.vhd` e `Zihpm/hpm_counter_bank.vhd`; `equals` e `not_equals` em `shared/reg_file.vhd` (bypass do banco de registradores); `log2_ceil` em `I-E/alu.vhd` (largura do deslocamento); `to_sl` em `Zicsr/csr_file.vhd`; `pick` em `Zicsr/csr_value_consts.vhd` |
| Memory | `log2_exact` em `RAM/FPGA/Cyclone-V/ram.vhd`, `RAM/SoC/ram_chip.vhd`, `RAM/SoC/ram_simulation.vhd`, `RAM/SoC/onchip_ram_port.vhd`, `RAM/SoC/sim/onchip_ram_system.vhd`, `RAM/SoC/sim/sram_model.vhd`, `RAM/SoC/sram_ctrl.vhd`, `cache/SoC/cache_pkg.vhd`, `cache/SoC/dcache.vhd`, `cache/SoC/flash_chip.vhd`, `cache/SoC/flash_cmd_port.vhd`, `cache/SoC/sim/flash_dual_system.vhd`, `ROM/Cyclone-V/boot_memory.vhd`, `ROM/Cyclone-V/flash.vhd`, `ROM/Cyclone-V/flash_store.vhd`, `ROM/SoC/epcs_xip.vhd`, `ROM/SoC/max10_xip.vhd`, `ROM/SoC/lut_flash.vhd`, `ROM/SoC/rom_simulation.vhd`, `ROM/SoC/flash_simulation.vhd`, `ROM/SoC/nor_flash_ctrl.vhd`, `ROM/SoC/sim/flash_system.vhd`, `ROM/SoC/sim/nor_flash_ctrl_tb.vhd` e `ROM/SoC/sim/nor_flash_model.vhd`; `word_array_t` em `RAM/SoC/ram_chip.vhd`; `is_power_of_two` em `cache/SoC/dcache.vhd`; `to_sl` em `cache/SoC/dcache.vhd`; `pick` em `RAM/SoC/sdram/sdram_arbiter.vhd` e `cache/SoC/dcache.vhd` |
| Peripherals | `log2_exact` em `flash-controller/soc/flash_controller.vhd`; `log2_ceil` nas pastas `HDMI/`, `MIPI/`, `TV/` e `video/`; `to_sl` nas pastas `ETH/`, `HDMI/`, `MIPI/`, `WIFI/`, `audio/` e `video/`; `pick` nas pastas `HDMI/` e `video/` |
| Insper-RISC-V | `log2_exact` em `src/cyclone-v/external-data/external-data_top.vhd`, `src/simulation/internal-mem/quartus/core_fpga_test.vhd` e `tests/vhdl/fpga_ip_models.vhd`; `pick` no `config_pkg.vhd` de cada plataforma |
| Common-Components | `word_array_t` em `mux_tree.vhd`, `mux_16x1.vhd`, `mux_32x1.vhd` e `mux_64x1.vhd`; `resize_exact` e `pick` em `config_pkg.vhd`; `pick` em `rhti_pkg.vhd` e `trace_stream_pkg.vhd`; `reduce_and` em `onehot_decoder.vhd`; e os testbenches de `tests/vhdl/` |

## 5. Permanência no Common-Components

O pacote é usado pelo Core, pelo Memory, pelo Peripherals e pelo Insper-RISC-V. Por ser compartilhado entre todos os repositórios, ele permanece no Common-Components, e nenhum deles redefine uma função com o mesmo papel (regra 7 da seção 5 do `CONTRIBUTING.md`).

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../LICENSE).
