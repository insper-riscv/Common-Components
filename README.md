# Common-Components

🌐 [Português](README.md) · [English](README.en.md)

Common-Components é a biblioteca de blocos genéricos de VHDL dos processadores RISC-V da organização.

O [Core](https://github.com/insper-riscv/Core), a [Memory](https://github.com/insper-riscv/Memory), os [Peripherals](https://github.com/insper-riscv/Peripherals) e o [Insper-RISC-V](https://github.com/insper-riscv/Insper-RISC-V) importam estes blocos como submódulo do Git. Assim, cada bloco existe uma só vez.

## 1. O que há aqui

Os blocos ficam em `src/`.

### 1.1. Registradores e aritmética

| Bloco | Função |
| :--- | :--- |
| `adder` | Somador sem sinal de largura configurável. |
| `counter64` | Contador de até 64 bits, lido e escrito em duas metades. |
| `flip_flop` | Flip-flop de 1 bit com habilitação e reset assíncrono. |
| `generic_register` | Registrador de largura configurável com habilitação e reset assíncrono. |
| `clearable_register` | Registrador com habilitação e limpeza síncrona. |

### 1.2. Seleção e decodificação

| Bloco | Função |
| :--- | :--- |
| `mux_2x1`, `mux_4x1`, `mux_8x1` | Multiplexadores de 2, 4 e 8 entradas. |
| `mux_16x1`, `mux_32x1`, `mux_64x1` | Multiplexadores de 16, 32 e 64 entradas. |
| `mux_tree` | Multiplexador em árvore, com o número de entradas configurável. |
| `onehot_decoder` | Decodificador de índice binário para one-hot. |

### 1.3. Sinais e placa

| Bloco | Função |
| :--- | :--- |
| `synchronizer` | Leva um sinal de um domínio de clock para outro. |
| `tristate_buffer_1bit` | Buffer de três estados de 1 bit. |
| `altera/virtual_jtag` | Virtual JTAG da Intel, só para FPGA (exige a biblioteca `altera_mf`). |

### 1.4. Pacotes

| Pacote | Função |
| :--- | :--- |
| `config_pkg` | Configuração do processador: base da ISA, extensões, caches e mapa de memória. |
| `rhti_pkg` | Interface entre o hart e o codificador de trace (`RHTI`). |
| `trace_control_pkg` | Registradores de controle do trace. |
| `trace_stream_pkg` | Fluxo entre codificador, funil e destinos de trace. |
| `utils_pkg` | Tipos e funções auxiliares, como comparação, redução de bits e `log2_ceil`. |

No `config_pkg`, os prefixos `ISA_`, `PRIV_` e `MEM_` indicam extensão, recurso privilegiado e sistema de memória. O arquivo daqui traz os valores padrão, e cada plataforma o troca por uma versão própria.

## 2. Como usar e testar

### 2.1. Usar num projeto

Adicione o repositório como submódulo.

```bash
git submodule add https://github.com/insper-riscv/Common-Components.git src/common
```

A chave `provides` do [paths.yaml](paths.yaml) lista, para cada componente, os fontes na ordem de compilação e os componentes de que ele depende.

### 2.2. Testar

As ferramentas necessárias vêm na imagem `ci-vhdl` do [Infra](https://github.com/insper-riscv/Infra). Na raiz do repositório clonado, abra um terminal nela.

```bash
docker run --rm -it --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -v "$PWD":/work -w /work ghcr.io/insper-riscv/ci-vhdl:latest bash
```

Dentro dele, rode as verificações.

```bash
uv sync      # dependências Python
make check   # sintaxe VHDL-2008
make test    # testes de cada bloco (um só: make test TEST=Adder)
make paths   # caminhos do paths.yaml e árvore do repositório
make formal  # provas formais
```

## 3. Por onde começar

| Quero | Leia |
| :--- | :--- |
| Ver as portas e o comportamento de um bloco | [Índice da documentação](docs/pt-br/README.md) |
| Escolher extensões e mapa de memória | [config_pkg](docs/pt-br/packages/config_pkg.md) |
| Entender os testes | [Testes por bloco](docs/pt-br/tests/tests.md) |
| Entender as provas formais | [Verificação formal](docs/pt-br/formal/formal.md) |
| Contribuir | [Guia de contribuição](CONTRIBUTING.md) |

## 4. Autoria e licença

Os autores estão em [AUTHORS.md](AUTHORS.md) e os dados para citação em [CITATION.cff](CITATION.cff).

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](LICENSE).
