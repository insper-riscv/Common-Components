# Common-Components

🌐 [Português](README.md) · [English](README.en.md)

Blocos genéricos de VHDL que o [Core](https://github.com/insper-riscv/Core), a [Memory](https://github.com/insper-riscv/Memory), os [Peripherals](https://github.com/insper-riscv/Peripherals) e o [Insper-RISC-V](https://github.com/insper-riscv/Insper-RISC-V) compartilham. Cada bloco existe aqui uma só vez, e os demais repositórios o importam como submódulo (`src/common` no Core, na Memory e nos Peripherals, e `Common-Components` no Insper-RISC-V).

## 1. Documentação

- [docs/pt-br](docs/pt-br/README.md): uma página por entidade e pacote de `src/`, com finalidade, genéricos, portas, comportamento e pontos de uso; o espelho em inglês fica em `docs/en`.
- [AUTHORS.md](AUTHORS.md): autores dos blocos, com nome e conta do GitHub.
- [CONTRIBUTING.md](CONTRIBUTING.md): regras obrigatórias de contribuição, norma VHDL-2008, nomenclatura, cabeçalhos, docstrings e verificação antes de abrir Pull Request.
- [CITATION.cff](CITATION.cff): metadados para citação do software.

## 2. Conteúdo

Os fontes ficam em `src/`.

| Arquivo | Bloco |
| :--- | :--- |
| `adder.vhd` | Somador parametrizável |
| `flip_flop.vhd` | Flip-flop de 1 bit com habilitação e reset assíncrono |
| `generic_register.vhd` | Registrador parametrizável com habilitação e reset assíncrono |
| `clearable_register.vhd` | Registrador paralelo com clear síncrono e habilitação, composto sobre o `generic_register` |
| `mux_2x1.vhd`, `mux_4x1.vhd`, `mux_8x1.vhd`, `mux_16x1.vhd`, `mux_32x1.vhd`, `mux_64x1.vhd`, `mux_tree.vhd` | Multiplexadores de 2, 4, 8, 16, 32, 64 e N entradas |
| `onehot_decoder.vhd` | Decodificador one-hot |
| `tristate_buffer_1bit.vhd` | Buffer de três estados de 1 bit |
| `synchronizer.vhd` | Sincronizador de cruzamento de domínios de clock, com `stages` flip-flops em série e `data_width` bits independentes |
| `altera/virtual_jtag.vhd` | Virtual JTAG da Intel (`sld_virtual_jtag`) com índice de instância e largura de IR por genérico, só para FPGA (exige a biblioteca `altera_mf`) |
| `config_pkg.vhd` | Pacote de constantes de elaboração que espelha o `platform.yaml`: base da ISA (`RV64`, `RVE`), largura do endereço (`ADDR_BITS`), subtipos `word_st`, `reg_st`, `addr_st` e `map_addr_st`, uma constante `ISA_*`, `PRIV_*` ou `MEM_*` por extensão, recurso privilegiado e cache, o mapa de memória em bytes e as funções `isa_string` e `check_isa`. Os nomes anteriores (`IS_64`, `IS_E` e `HAS_*`) seguem como alias. O topo de uma plataforma troca o arquivo por uma versão gerada com o mesmo nome |
| `counter64.vhd` | Contador de até 64 bits em duas metades, com vai-um registrado, escrita por metade e pulso de estouro; a largura da palavra vem do `config_pkg` |
| `utils_pkg.vhd` | Tipos e funções auxiliares: comparação de vetores (`equals`, `not_equals`, `is_equal_dynamic`), inversão de bits (`reverse_vector`), redução OU e E em árvore (`reduce_or`, `reduce_and`) e `log2_ceil` |

## 3. Verificação

```bash
git clone https://github.com/insper-riscv/Common-Components.git
cd Common-Components
uv sync

make check   # verificação de sintaxe VHDL-2008 de todos os fontes, em ordem de dependência (GHDL)
make test    # testes por entidade em cocotb (make test TEST=Adder para um alvo)
make paths   # caminhos do paths.yaml e árvore do repositório (riscv-tools)
make formal  # provas formais (SymbiYosys) em formal/, com o engine de FORMAL_ENGINE
```

Cada bloco tem um teste de entidade em `tests/python/unittests/`, e o catálogo que os conduz é o `tests/python/tests.json`. Os invólucros de teste em `tests/vhdl/` achatam os tipos que o cocotb não enxerga (`mux_tree`, `utils_pkg`, `config_pkg`). As ferramentas (GHDL, Yosys, SymbiYosys, uv e `riscv-tools`) vêm da imagem `ci-vhdl` do repositório [Infra](https://github.com/insper-riscv/Infra), onde a integração contínua executa.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](LICENSE).
