# MakerWorld to Kobra X Converter (OrcaSlicer 2.5+)

[![Support on Ko-fi](https://img.shields.io/badge/Ko--fi-Support%20this%20project-FF5E5B?style=for-the-badge&logo=ko-fi&logoColor=white)](https://ko-fi.com/rukasus)
[![Version](https://img.shields.io/badge/Version-v1.0.0-009688?style=for-the-badge)](./makerworld_kobra_x_any.py)
[![OrcaSlicer](https://img.shields.io/badge/OrcaSlicer-2.5.0%2B-2563EB?style=for-the-badge)](https://github.com/SoftFever/OrcaSlicer)

**Language / Idioma:** [English](#english) · [Português (BR)](#português-br)

---

## English

Cross-platform **OrcaSlicer 2.5.0+** plugin that adds a dedicated **`MakerWorld → Kobra X`** tab inside OrcaSlicer. Drop any `.3mf` downloaded from **MakerWorld** (Bambu Lab A1 / A1 Mini / P1S / X1C) and download a clean `.3mf` ready for the **Anycubic Kobra X**.

### What it does
- **Replaces only the machine/hardware specs** with the **stock `Anycubic Kobra X 0.4 nozzle`** profile (`260×260×260 mm`, `klipper`, stock start/end/change_filament G-code).
- **Preserves the creator's print settings:** layer height, walls, infill, supports, seam, ironing, fuzzy skin, and multi-color painting (`Metadata/model_settings.config`).
- **Preserves original filament colors & types** (`PLA`, `PETG`, `TPU`, `ABS`, `ASA`), mapped to stock Anycubic Kobra X system filament presets.
- **Fixes Bambu Studio 2.8+ → OrcaSlicer incompatibilities:** normalizes scalar list fields, converts `ensure_vertical_shell_thickness: enabled → ensure_all`, prevents `filament_z_hop = 0` with `Slope Lift`, and strips conflicting per-plate Bambu overrides.
- **100% local & offline:** zero external network calls, zero third-party dependencies.

### Support
If this plugin helped you, consider buying me a coffee on Ko-fi: [https://ko-fi.com/rukasus](https://ko-fi.com/rukasus)

---

## Português (BR)

Plugin multiplataforma para **OrcaSlicer 2.5.0+** que adiciona uma aba dedicada **`MakerWorld → Kobra X`** dentro do OrcaSlicer. Arraste qualquer `.3mf` baixado do **MakerWorld** (Bambu Lab A1 / A1 Mini / P1S / X1C) e baixe o `.3mf` convertido para a **Anycubic Kobra X**.

### O que ele faz
- **Altera apenas a máquina e especificações de hardware** para o perfil **padrão de fábrica `Anycubic Kobra X 0.4 nozzle`** (`260×260×260 mm`, `klipper`, start/end/change_filament G-code originais).
- **Mantém as configurações originais do criador:** altura de camada, paredes, preenchimento, suportes, costura, ironing e pintura multi-cor (`Metadata/model_settings.config`).
- **Mantém cores e tipos de filamento originais** (`PLA`, `PETG`, `TPU`, `ABS`, `ASA`), mapeados para os perfis padrão de sistema da Anycubic Kobra X.
- **Corrige incompatibilidades Bambu Studio 2.8+ → OrcaSlicer:** normaliza listas escalares, converte `ensure_vertical_shell_thickness: enabled → ensure_all`, protege `filament_z_hop` com `Slope Lift` e remove overrides conflitantes.
- **100% local:** sem chamadas de rede externas e sem dependências.

### Apoie o Projeto
Se este plugin ajudou você, considere apoiar no Ko-fi: [https://ko-fi.com/rukasus](https://ko-fi.com/rukasus)
