# Testes por bloco

🌐 [Português](../../pt-br/tests/tests.md) · [English](../../en/tests/tests.md)

## 1. O que é testado

Cada bloco de `src/`, menos o `virtual_jtag`, tem um teste de entidade em cocotb, simulado no GHDL. O `virtual_jtag` depende da biblioteca `altera_mf` da Intel e fica fora da simulação.

Os generics fora da faixa têm testes próprios. O alvo `GenericRanges` do catálogo elabora o somador, os registradores, os multiplexadores e o `synchronizer` com um valor inválido e exige a falha, e confere que o `flip_flop` sem `i_rst` ligado é recusado. O `onehot_decoder` e o `config_pkg` conferem as próprias faixas nos seus alvos.

| Caminho | Conteúdo |
| :--- | :--- |
| `tests/python/unittests/` | Os testes de cada bloco. |
| `tests/python/tests.json` | O catálogo, com o topo, os fontes e os parâmetros de cada alvo. |
| `tests/vhdl/` | Invólucros que achatam os tipos que o cocotb não enxerga (`mux_tree`, `utils_pkg` e `config_pkg`) e conferem os pacotes de trace (`trace_pkg_tb`). |

## 2. Rodando

```bash
uv sync
make test              # todos os alvos do catálogo
make test TEST=Adder   # um alvo do catálogo
```

Cada alvo compila e simula numa pasta própria, `tests/python/sim_build/<alvo>`, onde ficam o `results.xml` e o `waves.ghw`. O `make clean` apaga essas pastas.

As ferramentas vêm da imagem `ci-vhdl` do repositório [Infra](https://github.com/insper-riscv/Infra), a mesma em que a integração contínua executa.

Veja também a [verificação formal](../formal/formal.md).

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../LICENSE).
