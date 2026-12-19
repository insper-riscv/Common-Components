# Testes por bloco

🌐 [Português](../../pt-br/tests/tests.md) · [English](../../en/tests/tests.md)

## 1. O que é testado

Cada bloco de `src/`, menos o `virtual_jtag`, tem um teste de entidade em cocotb, simulado no GHDL. O `virtual_jtag` depende da biblioteca `altera_mf` da Intel e fica fora da simulação.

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

As ferramentas vêm da imagem `ci-vhdl` do repositório [Infra](https://github.com/insper-riscv/Infra), a mesma em que a integração contínua executa.

Veja também a [verificação formal](../formal/formal.md).

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../LICENSE).
