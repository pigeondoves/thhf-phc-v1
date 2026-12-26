---
pipeline_tag: text-generation

**English** | [简体中文](README.zh-CN.md)

library_name: custom
language:
- ru
- zh
tags:
- non-transformer
- lean4
- proof-carrying-ai
- hyperbolic-geometry
- tropical-algebra
- port-hamiltonian
- tcm
license: mit
---

# THHF-PHC-v1: Tropical-Hamiltonian Hyperbolic Fibration (Proof-Carrying Non-Transformer AI)

**THHF-PHC-v1** is a zero-transformer, proof-carrying neuro-symbolic architecture combining:
1. **Poincaré Ball \(𝔹¹⁶\) Hyperbolic Atlas (`.phb`):** 151,936 tokens & concepts aligned via Orthogonal Procrustes.
2. **Small-World Connectome (`.cnb`):** 32 cortical-like hyperbolic columns with bilateral cross-meridian routing (*Zuo Bing You Qu*).
3. **Tropical Min-Plus Connectome (`.tcb`):** 618 polar state ports (`Bu+` / `Se-`) where toxic or non-viable paths are algebraically annihilated into `+∞`.
4. **Port-Hamiltonian Meridian Dynamics (`libqi_sim.so`):** Continuous energy-conserving ODE solver calibrated with EWC protection and *Zi-Wu Liu-Zhu* circadian rhythms.
5. **THHF-Lean Library (40 verified `.lean` modules):** Automated `model_to_lean` compiler that translates binary weight matrices into constructive `Nat` proofs and verifies safety invariants before execution.

## Benchmark & Verification Highlights
- **Inference Latency:** ~50–95 ms on CPU (0 GPU required, < 25 MB RAM footprint).
- **Canonical Coverage (259 Clinical Cases):** **100.0%** (`48.3%` direct meridian match, `68.3%` *Biao-Li* exterior-interior match, `100.0%` full *Wu-Xing Sheng/Ke* & Extraordinary Vessels match).
- **Formal Guarantees (`lean_core/ + lean_medical/`):** Verified absence of 2-cycles on identical channels, unconditional distal port safety clamping (`SAT = 0`), and *Suwen Zhi-Hua* root preservation.

## Interactive 3D Acupuncture Simulator (Qi Bo · Z-Anatomy)

Launch the unified 3D simulator + Proof-Carrying TCM engine with a single command (no GPU required):

```bash
python3 fusion_launcher.py
# Open http://localhost:5174/
```

* **One-Click Multilingual UI (`RU` / `EN` / `中文`):** Instant switching via the top-left globe dock with full localization of clinical cases, *De-Qi* depth telemetry, anamnesis templates, and canonical *Huangdi Neijing* citations.
* **Anatomical 3D Body & 361 Acupoints:** Interactive layer toggles (skin, muscle, bone, vessels, nerves, organs, ligaments), meridian pathways, and safe-depth needle clamping (`SAT = 0`).

## Repository Structure

```text
thhf-phc-v1/
├── fusion_launcher.py   # Unified HTTP + API server (3D UI + C/Python TCM Core)
├── dist/                # Ready-to-run production web bundle & 3D assets
├── web/                 # 3D Z-Anatomy viewer source (TypeScript / Vite) & meridian data
├── python_api/          # Hyperbolic router, fibration engine, i18n & anamnesis manager
├── runtime_c/           # Zero-dependency C kernels (Poincaré, CNB, Tropical, Port-Hamiltonian)
├── lean_core/           # Formal Lean 4 proofs of topological & routing invariants
├── lean_medical/        # Formal Lean 4 proofs of TCM classics & distal safety clamping
├── weights/             # Packed organism container (.bin) & canonical SQLite KB (.db)
├── resources/           # Native localization string tables (en / ru / zh)
└── tests/               # Smoke & zero-hardcode verification tests
```
