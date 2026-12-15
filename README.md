# MakerWorld to Anycubic Converter (OrcaSlicer 2.5+)

[![Support on Ko-fi](https://img.shields.io/badge/Ko--fi-Support%20this%20project-FF5E5B?style=for-the-badge&logo=ko-fi&logoColor=white)](https://ko-fi.com/rukasus)
[![Version](https://img.shields.io/badge/Version-v1.1.0-009688?style=for-the-badge)](./makerworld_kobra_x_any.py)
[![OrcaSlicer](https://img.shields.io/badge/OrcaSlicer-2.5.0%2B-2563EB?style=for-the-badge)](https://github.com/SoftFever/OrcaSlicer)

**Language / Idioma:** [English](#english) · [Português (BR)](#português-br)

---

## English

Cross-platform **OrcaSlicer 2.5.0+** plugin that adds a dedicated **`MakerWorld → Anycubic`** tab inside OrcaSlicer. Convert any `.3mf` downloaded from **MakerWorld** (Bambu Lab A1 / A1 Mini / P1S / X1C / Prusa) to **any Anycubic printer** (**Kobra X**, **Kobra S1 / S1 Max**, **Kobra 3 / V2 / Max / Max V2**, **Kobra 2 series**, and classic Anycubic printers).

### What it does
- **★ Use Active OrcaSlicer Profiles (Auto):** Reads your currently selected Printer, Process, and Filament profiles live from OrcaSlicer (`orca.host.preset_bundle()`), preserving your preferred/custom profiles automatically (plus all stock Anycubic printers in the manual list).
- **Replaces only the machine/hardware specs** with the **stock Anycubic printer profile** you choose (Kobra X, Kobra S1, Kobra 3, Kobra 2, etc.).
- **Preserves the creator's print settings:** layer height, walls, infill, supports, seam, ironing, fuzzy skin, and multi-color painting (`Metadata/model_settings.config`).
- **Preserves original filament colors & types** (`PLA`, `PETG`, `TPU`, `ABS`, `ASA`), mapped to stock Anycubic system filament presets.
- **Fixes Bambu Studio 2.8+ → OrcaSlicer incompatibilities:** normalizes scalar list fields, converts `ensure_vertical_shell_thickness: enabled → ensure_all`, prevents `filament_z_hop = 0` with `Slope Lift`, and strips conflicting per-plate Bambu overrides.
- **100% local & offline:** zero external network calls, zero third-party dependencies.

### Support
If this plugin helped you, consider buying me a coffee on Ko-fi: [https://ko-fi.com/rukasus](https://ko-fi.com/rukasus)

---

## Português (BR)

Plugin multiplataforma para **OrcaSlicer 2.5.0+** que adiciona uma aba dedicada **`MakerWorld → Anycubic`** dentro do OrcaSlicer. Converta qualquer `.3mf` baixado do **MakerWorld** (Bambu Lab A1 / A1 Mini / P1S / X1C / Prusa) para **qualquer impressora Anycubic** (**Kobra X**, **Kobra S1 / S1 Max**, **Kobra 3 / V2 / Max / Max V2**, **linha Kobra 2** e modelos clássicos).

### O que ele faz
- **★ Usar Perfis Ativos no OrcaSlicer (Automático):** Lê ao vivo a Impressora, o Processo e os Filamentos já selecionados no OrcaSlicer (`orca.host.preset_bundle()`), preservando seus perfis preferidos automaticamente (mantendo também todas as impressoras Anycubic na lista manual).
- **Altera apenas a máquina e especificações de hardware** para o perfil **padrão de fábrica** da impressora Anycubic escolhida.
- **Mantém as configurações originais do criador:** altura de camada, paredes, preenchimento, suportes, costura, ironing e pintura multi-cor (`Metadata/model_settings.config`).
- **Mantém cores e tipos de filamento originais** (`PLA`, `PETG`, `TPU`, `ABS`, `ASA`), mapeados para os perfis padrão de sistema da Anycubic.
- **Corrige incompatibilidades Bambu Studio 2.8+ → OrcaSlicer:** normaliza listas escalares, converte `ensure_vertical_shell_thickness: enabled → ensure_all`, protege `filament_z_hop` com `Slope Lift` e remove overrides conflitantes.
- **100% local:** sem chamadas de rede externas e sem dependências.

### Apoie o Projeto
Se este plugin ajudou você, considere apoiar no Ko-fi: [https://ko-fi.com/rukasus](https://ko-fi.com/rukasus)
