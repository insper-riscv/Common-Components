# Guia de Contribuição

🌐 [Português](CONTRIBUTING.md) · [English](CONTRIBUTING.en.md)

Este documento define as regras obrigatórias de codificação (VHDL, C, Python e Markdown), organização estrutural, documentação e verificação para qualquer contribuição ao repositório `Common-Components`.

## 1. Normas VHDL e Compatibilidade de Síntese

Todo código de hardware do projeto é escrito e validado sob a norma **IEEE 1076-2008 (VHDL-2008)**, compilado no GHDL com a flag `--std=08` e sintetizado no Quartus Prime.

| Regra | Especificação |
| :--- | :--- |
| Norma da linguagem | VHDL-2008 (`--std=08`) em todos os arquivos `.vhd` |
| Pacotes IEEE permitidos | Apenas `ieee.std_logic_1164.all` e `ieee.numeric_std.all` |
| Pacotes proibidos | `std_logic_arith`, `std_logic_unsigned` e `std_logic_signed` nunca devem ser utilizados |
| Instanciação de módulos | Instanciação direta de entidade (`inst_nome : entity work.nome_da_entidade`) para todo código do projeto, sem exceção e sem declaração `component`. A única exceção é a lista estreita de primitivas de fabricante sem entidade visível ao VHDL, definida em `vendor_primitives.yaml` do `riscv-tools`; `altsyncram` e `sld_virtual_jtag` (exigem `library altera_mf;`) e `sdram_platform_pll` (sem biblioteca) levam `component`, porque o Quartus Lite 25.1 recusa a instanciação direta delas (erro 10481); as macros do alvo ASIC (`rom_1r`, `sram_1rw`, `sram_2rw` e `io_pad_bidir`) também levam `component`, porque não têm arquitetura. PLL gerado e documentado entra em `tree.vhdl_style.exclude` do `paths.yaml` |
| Mapeamento de portas (`port map`) | Associar sempre por nome (`i_porta => sinal`) e utilizar sinais intermediários para expressões lógicas ou fatias dinâmicas, pois o GHDL exige expressões globalmente estáticas nos formais/atuais de porta |
| Funções `minimum` e `maximum` | Proibidas, pois o Quartus Lite as recusa (erro 10482) e o GHDL as aceita; usar uma função local com `if`. O `make check` rejeita o uso |
| Inferência de latches | Todo sinal atribuído em processo combinacional ou atribuição condicional deve receber valor padrão explícito em todos os ramos (`else` / `when others =>`) |

A norma de referência é a [IEEE Std 1076-2008, IEEE Standard VHDL Language Reference Manual](https://standards.ieee.org/ieee/1076/3666/). Em trabalhos acadêmicos, cite-a com a entrada BibTeX abaixo:

```bibtex
@misc{ieee1076,
  title        = {IEEE Standard VHDL Language Reference Manual},
  author       = {{IEEE}},
  year         = {2008},
  note         = {IEEE Std 1076-2008},
  howpublished = {\url{https://standards.ieee.org/ieee/1076/3666/}}
}
```

A organização em blocos reutilizáveis com interfaces e parâmetros explícitos segue a [IEEE Std 1685, IEEE Standard for IP-XACT](https://standards.ieee.org/ieee/1685/10583/), cuja entrada BibTeX é:

```bibtex
@misc{ieee1685,
  title        = {IEEE Standard for IP-XACT, Standard Structure for Packaging, Integrating, and Reusing IP within Tool Flows},
  author       = {{IEEE}},
  year         = {2022},
  note         = {IEEE Std 1685-2022},
  howpublished = {\url{https://standards.ieee.org/ieee/1685/10583/}}
}
```

A metodologia de projeto para reuso de blocos de hardware segue o livro *Reuse Methodology Manual for System-on-a-Chip Designs* (3ª edição, Springer, 2002), de Keating e Bricaud, obra com direitos autorais cujo acesso depende de compra ou de biblioteca institucional:

```bibtex
@book{keating2002rmm,
  title     = {Reuse Methodology Manual for System-on-a-Chip Designs},
  author    = {Keating, Michael and Bricaud, Pierre},
  edition   = {3},
  year      = {2002},
  publisher = {Springer},
  isbn      = {978-1402071416}
}
```

## 2. Norma C e Programas de Teste

Todo código em C do projeto, onde quer que esteja (programas de teste, runtime e código de inicialização das plataformas), é escrito sob a norma **ISO/IEC 9899:2024 (C23)** e compilado com a flag `-std=c23`. O C é a linguagem dos programas que exercitam o processador, e é por meio deles que os módulos de hardware são verificados na simulação e na placa.

| Regra | Especificação |
| :--- | :--- |
| Norma da linguagem | C23 (`-std=c23`) em todos os arquivos `.c` e `.h` |
| Extensões do compilador | Não utilizar extensões GNU quando houver equivalente na norma |
| Biblioteca padrão | picolibc, conforme a imagem de toolchain do Infra |

A norma de referência é a [ISO/IEC 9899:2024, Programming languages: C](https://www.iso.org/standard/82075.html). Em trabalhos acadêmicos, cite-a com a entrada BibTeX abaixo:

```bibtex
@misc{iso9899,
  title        = {Programming languages --- C},
  author       = {{ISO/IEC}},
  year         = {2024},
  note         = {ISO/IEC 9899:2024},
  howpublished = {\url{https://www.iso.org/standard/82075.html}}
}
```

## 3. Nomenclatura e Prefixos Obrigatórios em VHDL

Todos os identificadores de código devem ser escritos em **inglês**, enquanto todos os comentários e cabeçalhos devem ser escritos em **português**.

| Elemento VHDL | Convenção | Exemplos |
| :--- | :--- | :--- |
| Entidades, arquiteturas e pacotes | `snake_case` | `mux_2x1`, `generic_register`, `utils_pkg`, `rtl` |
| Portas de entrada (`in`) | Prefixo obrigatório `i_` + `snake_case` | `i_clk`, `i_rst`, `i_enable`, `i_sel` |
| Portas de saída (`out`) | Prefixo obrigatório `o_` + `snake_case` | `o_d` |
| Generics | `snake_case` descritivo | `data_width`, `selector_width`, `num_inputs`, `clear_value` |
| Constantes (`constant`) | `UPPER_SNAKE_CASE` | `NO_RESET` |
| Tipos (`type`) | `snake_case` com sufixo `_t` | `word_array_t` |
| Subtipos (`subtype`) | `snake_case` com sufixo `_st` | `word_st`, `addr_st` |
| Sinais e variáveis internas | `snake_case` | `load_enable`, `load_data`, `mux_levels` |
| Rótulos de instância | Prefixo `inst_` + `snake_case` | `inst_register`, `inst_tree`, `inst_lo` |
| Rótulos de generate | Prefixo `gen_` + `snake_case` | `gen_has_m`, `gen_lanes` |
| Rótulos de processo | Prefixo `proc_` + `snake_case`, obrigatório em todo processo e repetido em `end process` | `proc_regs`, `proc_next_state`, `proc_sync_done` |

## 4. Cabeçalhos (Headers) e Docstrings em VHDL

### 4.1. Cabeçalho Obrigatório de Arquivo

Todo arquivo `.vhd` deve iniciar com um bloco de cabeçalho (`-- ====...====`) em português descrevendo a responsabilidade arquitetural do pacote ou da entidade. Nenhuma linha de VHDL passa de 120 caracteres, o padrão do VSG, e nenhum arquivo passa de 2000 linhas nem processo de 500:

```vhdl
-- ============================================================================
-- <Título curto do pacote ou entidade>
-- ============================================================================
-- <Descrição clara em português da função do módulo no processador,
--  interfaces principais, invariantes de ciclo/latência ou parâmetros.>
-- ============================================================================
```

Seções internas de uma arquitetura devem utilizar separadores com hífens simples (`-- ----...----`).

### 4.2. Docstring Individual Acima de Cada Declaração

Cada declaração individual de `generic`, `port`, `constant`, `subtype`, `type`, `signal`, `alias` e `variable` deve possuir seu próprio comentário descritivo em português imediatamente na linha acima. Comentários na mesma linha (inline ao final da linha) não substituem a docstring acima da declaração:

```vhdl
entity mux_2x1 is
    generic(
        -- Largura em bits dos barramentos de entrada e saída
        data_width : natural := 8
    );
    port(
        -- Entrada selecionada quando i_sel vale '0'
        i_d0  : in  std_logic_vector(data_width - 1 downto 0);
        -- Entrada selecionada quando i_sel vale '1'
        i_d1  : in  std_logic_vector(data_width - 1 downto 0);
        -- Bit seletor entre i_d0 ('0') e i_d1 ('1')
        i_sel : in  std_logic;
        -- Saída multiplexada resultante
        o_d   : out std_logic_vector(data_width - 1 downto 0)
    );
end entity mux_2x1;
```

## 5. Projeto para Reuso e Proibição de Duplicação

O projeto segue a prática de *Design for Reuse* descrita no *Reuse Methodology Manual* (Keating e Bricaud). Cada regra abaixo se traduz em um critério verificável em revisão:

| # | Regra | Critério de revisão |
| :--- | :--- | :--- |
| 1 | **Blocos de propósito único:** separar controle, caminho de dados e interface de protocolo em entidades distintas | Uma entidade com mais de uma função deve ser dividida; um topo estrutural apenas conecta instâncias |
| 2 | **Parametrização por `generic` e constantes de pacote:** nenhuma largura, profundidade ou recurso fixado dentro da arquitetura | Nenhum literal mágico na lógica; códigos, endereços e seletores residem em pacotes de constantes |
| 3 | **Interfaces padronizadas e intercambiáveis:** entidades com a mesma assinatura de portas podem ser trocadas sem alterar quem as instancia | Trocar a arquitetura de um bloco não pode mudar suas portas nem seu comportamento observável de fora |
| 4 | **Portas enxutas:** a entidade expõe somente as portas e os generics que usa | Sinais ou generics "para uso futuro" não entram em uma entidade |
| 5 | **Dependência apenas das portas:** o nível superior conhece a declaração da entidade, nunca detalhes internos de sua arquitetura | O topo nunca carrega lógica fina de implementação |
| 6 | **Composição com blocos-folha já verificados:** reaproveitar primitivos existentes | Não reimplementar com processos ou operadores redundantes o que um primitivo ou um sinal já calculado fornece |
| 7 | **Um bloco existe uma só vez:** Core, Memory e Peripherals importam estes blocos como submódulo (`Common-Components`) | Nenhum outro repositório define um bloco genérico com o mesmo papel |

## 6. Guias da Organização

As regras de Python e Markdown são as dos guias da organização, mantidos em [`insper-riscv/.github`](https://github.com/insper-riscv/.github/tree/main/contributing). Este repositório acrescenta só o que está nas demais seções.

| Linguagem | Guia |
| :--- | :--- |
| Python (runner e testes em `tests/python/` e scripts em `formal/`) | [python.md](https://github.com/insper-riscv/.github/blob/main/contributing/pt-br/python.md) |
| Markdown (`README`, `CONTRIBUTING`, `AUTHORS` e `docs/`) | [markdown.md](https://github.com/insper-riscv/.github/blob/main/contributing/pt-br/markdown.md) |
| VHDL | [vhdl.md](https://github.com/insper-riscv/.github/blob/main/contributing/pt-br/vhdl.md), junto com as seções 1, 3, 4 e 5 deste documento |
| C | [c.md](https://github.com/insper-riscv/.github/blob/main/contributing/pt-br/c.md), junto com a seção 2 deste documento |

`README`, `CONTRIBUTING` e `AUTHORS` mantêm versões espelhadas em português (`*.md`) e em inglês (`*.en.md`), e a documentação em `docs/` mantém as pastas espelhadas `docs/pt-br/` e `docs/en/`.

## 7. Verificação Obrigatória Antes de Abrir Pull Request

Qualquer alteração em código, configuração ou documentação deve passar sem erros pelos comandos abaixo antes do envio:

```bash
riscv-tools --root . check-vhdl-style   # Estilo VHDL (cabeçalho, portas, docstrings e nomes)
riscv-tools --root . check-guides --lang python     # Guia de Python da organização (depois do uv sync)
riscv-tools --root . check-guides --lang markdown   # Guia de Markdown da organização
make check     # Verifica a sintaxe VHDL-2008 de todos os fontes em ordem topológica
make test      # Executa os testes por entidade (cocotb + GHDL)
make paths     # Confere os caminhos de paths.yaml e a árvore do repositório (riscv-tools check-tree)
make formal    # Executa as provas formais (SymbiYosys) com o engine de FORMAL_ENGINE (bitwuzla por padrão)
uv run --script formal/check_aggregate.py   # Testa o agregador das provas formais
```

Os jobs `VHDL: Formal (yices)`, `VHDL: Formal (bitwuzla)` e `VHDL: Formal (abc-bmc3)` do CI rodam as provas uma vez por engine e o job agregador `VHDL: Formal` decide a partir dos resultados: cada prova precisa ter uma resposta e os engines que responderam precisam concordar entre si e com o esperado. O nome `VHDL: Formal` é o check que o ruleset Only-PR da branch padrão exige, então renomeá-lo exige atualizar o ruleset junto; os jobs `VHDL: Formal (<engine>)` não são exigidos.

Warning no formal é erro. O fluxo de verificação formal varre a saída do GHDL e os logs do Yosys e do SymbiYosys depois de cada passo, inclusive nos mutantes, e falha apontando o arquivo e a linha do aviso. A correção é sempre no código ou nas propriedades, nunca em uma opção que esconda o aviso (`-Wno-*`). Um engine só fecha o arquivo de resultados com a linha `end` quando chega ao fim de todas as provas e mutantes sem aviso, e o agregador reprova o arquivo sem ela. Os detalhes estão em [docs/pt-br/formal/formal.md](docs/pt-br/formal/formal.md).

O job `Python: Lint` do CI instala o projeto com `uv sync --locked` e roda `riscv-tools --root . check-guides --lang python`, que executa as ferramentas do guia de Python da organização com a configuração de referência. O `pyproject.toml` guarda só caminhos e exceções deste repositório, nunca um conjunto de regras. O nome do job é o check que o ruleset Only-PR da branch padrão exige, então renomeá-lo exige atualizar o ruleset junto. O job `VHDL: Unit-Test` instala as dependências com `uv sync --locked --no-dev`.

Os jobs `Repository: Guides` e `Repository: Tree` rodam nos workflows `lint.yml` e `tree.yml`, sem passar pelo `CI: Reuse`, e o ruleset não os exige. Cada um desses workflows começa com o job `CI: Images`, que resolve o digest da imagem `ci-vhdl`. O `Repository: Guides` roda o `riscv-tools check-guides` sobre o Markdown, e o `Python: Lint` segue como o job do Python. O `Repository: Tree` roda o `riscv-tools check-tree --kind common-components` (seguido do `riscv-tools check-names`, que recusa nomes antigos), que confere os arquivos padrão, o espelho entre `docs/pt-br` e `docs/en` e o `paths.yaml`. Antes do push, rode `riscv-tools --root . check-guides --lang markdown` e corrija o que aparecer, sem suprimir o aviso.

Um pull request que muda código ou configuração sobe a versão do `pyproject.toml`, e a mesma no `uv.lock`, acima da versão da `main`; o job `Repository: Version-Bump` confere. Fica isento o que muda só documentação, `LICENSE`, `AUTHORS`, `CITATION.cff`, `codeclone.baseline.json`, `.github/` ou ponteiros de submódulo.

Ao adicionar, renomear ou remover qualquer arquivo versionado, atualize imediatamente:
- a lista de blocos do `README.md` e do `README.en.md`
- `tests/python/tests.json`
- `paths.yaml`
- os manifestos de fontes dos repositórios que importam o bloco

O CI roda essas verificações em cada pull request e em cada push na `main`. Num pull request de alguém de fora do projeto, ele só começa depois que um membro que pode fazer o merge aprova a execução na página do pull request.

## 8. Versões e Compatibilidade

Os repositórios Core, Memory, Peripherals e Insper-RISC-V consomem este repositório como submódulo, então o número da versão diz o que um ponteiro novo pode quebrar. Enquanto a versão for `0.x`, o segundo número muda quando a interface quebra e o terceiro quando não quebra.

| Mudança | Número que sobe |
| :--- | :--- |
| Renomear, remover ou mudar o tipo, o padrão ou a ordem de uma porta, de um generic, de uma entidade, de um pacote ou de uma constante pública | Segundo número (`0.x.0`) |
| Mudar o comportamento observável de um bloco, inclusive a faixa aceita de um generic | Segundo número (`0.x.0`) |
| Acrescentar uma entidade, uma porta com padrão, um generic com padrão ou uma função | Terceiro número (`0.x.y`) |
| Corrigir um defeito sem mudar a interface, e mudar só comentário, texto de mensagem, documentação ou teste | Terceiro número (`0.x.y`) |

Uma mudança que quebra a interface é anunciada no `CHANGELOG.md`, com o que usar no lugar, antes de entrar na `main`. Cada versão publicada ganha a tag `vX.Y.Z` no commit que a introduziu, o `CITATION.cff` recebe a `version` e a `date-released` dela, e o `CHANGELOG.md` move as mudanças de "Não publicado" para a seção da versão.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](LICENSE).
