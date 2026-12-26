---
license: mit
pipeline_tag: text-generation
library_name: custom
language:
  - en
  - ru
  - zh
tags:
  - non-transformer
  - lean4
  - proof-carrying-ai
  - hyperbolic-geometry
  - tropical-algebra
  - port-hamiltonian
  - traditional-chinese-medicine
  - zero-gpu
---

**English** | [Русский](README.ru.md) | [简体中文](README.zh-CN.md)

> **Branch Navigation:** You are viewing **`main`** (Headless CLI Engine, Zero-Dependency C Kernels & Lean 4 Formal Proofs).  
> Want the **Interactive 3D Acupuncture Simulator & Trilingual Web UI**? Switch to the **[`feat/qibo-3d-ui` branch](../../tree/feat/qibo-3d-ui)**.

# THHF-PHC-v1: Tropical-Hamiltonian Hyperbolic Fibration (Proof-Carrying Non-Transformer AI)

**THHF-PHC-v1** is a zero-transformer, proof-carrying neuro-symbolic diagnostic and reasoning architecture for Traditional Chinese Medicine (TCM) that runs on CPU (**0 GPU**, **< 150 MB RAM**, **< 150 ms latency**).

Instead of multi-gigabyte autoregressive LLMs that hallucinate acupoints and ignore clinical safety bounds, THHF-PHC replaces transformer layers with deterministic differential geometry, tropical semiring pruning, Port-Hamiltonian meridian dynamics, and **40 machine-checked Lean 4 theorems**.

---

## Core Five-Layer Fibration Architecture

1. **Knowledge Graph (`tcm_graph.db`):** SQLite FTS5 knowledge base with 363 WHO acupoints, *Huangdi Neijing* (*Suwen* / *Lingshu*), *Shanghan Lun*, and 1,257 structured *Yi'an* clinical cases.
2. **Poincaré Ball Hyperbolic Atlas (`organism_v1.phb`):** 151,936 multilingual tokens (EN / RU / ZH) embedded in a 16-dimensional Poincaré ball \(\mathbb{B}^{16}\) with Deep Equilibrium (DEQ) fixed-point convergence.
3. **Small-World Connectome (`organism_v2.cnb`):** Sparse CSR cortical-like connectome (\(p^* = 0.1614\), \(E/I = 89.6\%\)) with bilateral cross-meridian routing (*Zuo Bing You Qu* — left-to-right therapeutic transfer).
4. **Tropical–Hamiltonian Meridian Physics (`organism_v3.tcb`):** Port-Hamiltonian \((J - R)\) 48D tensor dynamics (\(12 \text{ channels} \times 4 \text{ substances: Qi, Blood, Heat, Dampness}\)) paired with Min-Plus tropical semiring \((\mathbb{N}_\infty, \min, +)\) apophatic pruning.
5. **Formally Verified Safety (`lean_core/` & `lean_medical/`):** 40 Lean 4 theorems proving routing stability, distal extremity needle depth clamping (`SafeDepthClamping.lean`), BMI–SAT fascial interface limits (`Zc013`), terminal state vetoes (`AnamnesisFolder.lean`), and zero-hardcode bytecode integrity (`BytecodeHardcodeAudit.lean`).

---

## Quick Start (Headless CLI)

```bash
git clone https://github.com
cd thhf-phc-v1
make
./thhf "Liver Qi stagnation with hypochondriac distension and wiry pulse"
```

### Interactive 3D Simulator
To launch the 3D Z-Anatomy acupuncture viewer with `Study` / `Exam` modes and ray-cast bone clearance checks, switch to **`feat/qibo-3d-ui`**:

```bash
git checkout feat/qibo-3d-ui
python3 fusion_launcher.py
```

## License

Released under the [MIT License](LICENSE).
