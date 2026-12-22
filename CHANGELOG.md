# Registro de Mudanças

🌐 [Português](CHANGELOG.md)

Este documento registra as mudanças de interface do `Common-Components` (generics, portas, nomes de entidades, de pacotes e de constantes, e mensagens de elaboração), para que Core, Memory, Peripherals e Insper-RISC-V saibam o que mudou entre dois ponteiros do submódulo. A política que decide o número de cada versão está na seção 8 do [CONTRIBUTING.md](CONTRIBUTING.md).

O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/). Cada versão publicada tem uma tag `vX.Y.Z` no commit que a introduziu.

## 1. Não publicado

### 1.1. Modificado

- `config_pkg`: o perfil `RVI20U32` deixa de exigir extensões, conforme a seção 4.1.2 do RISC-V Profiles, e `isa_string` passa a seguir a ordem de nomenclatura da especificação.
- `utils_pkg`, `config_pkg`: mensagens de `report` com acentuação correta; a mensagem de `log2_exact` passa para português.
- `clearable_register`: `clear_value` diferente de `'0'` ou `'1'` é recusado na elaboração.

## 2. Versão 0.10.1

### 2.1. Modificado

- `config_pkg`: a pilha de retorno maior que 0 exige `RETURN_MODE` diferente de `NONE`.

## 3. Anteriores

As versões até a 0.10.0 não têm registro neste arquivo; o histórico está nos commits e nos pull requests do repositório.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](LICENSE).
