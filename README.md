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

> **Branch Navigation:** You are viewing **`cli`** (Lightweight Headless Engine, Zero-Dependency C Kernels & Lean 4 Formal Proofs, **< 10 MB footprint**).  
> Looking for the **Interactive 3D Acupuncture Simulator, 4-Species Qi/Blood/Heat/Damp Flow Visualization & Trilingual Web UI**? Switch to the **[`main` branch](../../tree/main)**.

# THHF-PHC-v1 — Headless Formal TCM Reasoning Engine (`cli` Edition)

**THHF-PHC-v1 (Tropical-Hamiltonian Hyperbolic Fibration — Proof-Carrying)** is a deterministic, zero-transformer diagnostic and clinical reasoning engine for Traditional Chinese Medicine (TCM). Designed for headless servers, embedded environments, and formal verification pipelines, this branch strips away all 3D Z-Anatomy meshes and browser assets to run purely from the terminal (**0 GPU**, **< 80 MB RAM**, **< 50 ms latency**).

## 1. Why a Dedicated Headless `cli` Branch?

* **Ultra-Compact Footprint (< 10 MB):** Without Z-Anatomy `.glb` meshes and frontend bundles, the entire runtime fits under **10 MB** across three `mmap`-ready binary containers (`.phb`, `.cnb`, `.tcb`) and an indexed SQLite knowledge base (`tcm_graph.db`).
* **Zero-Hallucination Guarantees:** Every acupoint selection and meridian pathway is algebraically pruned via Min-Plus tropical semiring \((\mathbb{N}_\infty, \min, +)\) and bounded by machine-checked Lean 4 proofs.
* **Longitudinal Patient Memory (`Anamnesis/<id>.md`):** Tracks multi-turn clinical trajectories with write-time state consolidation (`SUPERSEDES` edges) and formal terminal-state clinical vetoes (`AnamnesisFolder.lean`).

## 2. Quick Start & CLI Usage

### Prerequisites
* **GCC / Clang** and **Make**
* **Python 3.10+** (standard library + NumPy + SQLite; **no PyTorch, CUDA, or llama.cpp required**)

### Build & Run
```bash
git clone -b cli https://github.com
cd thhf-phc-v1
make
./thhf "Liver Qi stagnation with hypochondriac distension and wiry pulse"
./thhf --train-mutants
python3 -m unittest discover -s tests
```

## 3. Five-Layer Mathematical Fibration (`π: E → B`)

| Layer | Binary / Kernel | Mathematical Mechanism |
| :--- | :--- | :--- |
| **\(\varphi_0\) Knowledge Graph** | `tcm_graph.db` | SQLite FTS5 + 363 WHO acupoints, *Huangdi Neijing* (*Suwen* / *Lingshu*), *Shanghan Lun*, and 1,257 structured *Yi'an* cases |
| **\(\varphi_1\) Hyperbolic Space** | `organism_v1.phb` (`libphb_runtime.so`) | 151,936 multilingual tokens (EN / RU / ZH) embedded in a 16D Poincaré ball \(\mathbb{B}^{16}\) with Procrustes alignment and DEQ fixed-point solver |
| **\(\varphi_2\) Connectome** | `organism_v2.cnb` (`libcnb_runtime.so`) | Sparse CSR Small-World neural avalanche network (\(p^* = 0.1614\), \(E/I = 89.56\%\), bilateral \(L \leftrightarrow R\) transfer `0.6147`, `deep_yin_gate = 0.7263`) |
| **\(\varphi_3\) Meridian Physics** | `organism_v3.tcb` (`libqi_sim.so`, `libtropical_forge.so`) | Port-Hamiltonian \((J - R)\) 48D tensor dynamics (\(12 \text{ channels} \times 4 \text{ substances}\)) + Min-Plus tropical solver + *Zc013* fascia depth |
| **\(\varphi_4\) Canon Narrator** | `python_api/logos_narrator.py` | Zero-hardcode synthesis grounded in *Ziwu Liuzhu* circadian watches and *Suwen* generation/control laws |

## 4. Formal Verification in Lean 4 (`40+ Theorems`)

* **`lean_core/`:** Proves hyperbolic routing contraction, topological fibration invariants, residual orthogonal decomposition (`ResidualDiscovery.lean`), and AST/bytecode zero-hardcode compliance (`BytecodeHardcodeAudit.lean`).
* **`lean_medical/`:** Proves distal extremity needle depth clamping (`SafeDepthClamping.lean`), BMI–SAT fascial interface depth bounds (`InterfaceDepth.lean`), terminal state clinical vetoes (`AnamnesisFolder.lean`), and EWC mutant subordination (`MutantRegularization.lean`).

## 5. Project Structure

```text
thhf-phc-v1/ (cli branch)
├── thhf                    # Main CLI & interactive REPL entrypoint
├── Makefile                # Native C kernel & runtime build rules
├── python_api/             # Five-layer fibration engine, hyperbolic router & anamnesis
├── runtime_c/              # Zero-dependency C kernels (Poincaré, PHB, CNB2, Qi-Sim, Tropical)
├── lean_core/              # Formal Lean 4 proofs of topological & routing invariants
├── lean_medical/           # Formal Lean 4 proofs of TCM classics & distal safety clamping
├── weights/                # Packed organism container (.thhf -> .phb / .cnb / .tcb / .db)
├── resources/              # Native localization string tables (en / ru / zh)
└── tests/                  # Unit, i18n & zero-hardcode verification tests
```

## Disclaimer & License

This software is a computational research tool for formal verification and Traditional Chinese Medicine modeling. It is not a certified medical device. Released under the [MIT License](LICENSE).
