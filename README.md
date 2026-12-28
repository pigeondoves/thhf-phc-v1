---
license: other
license_name: bsl-1.1
license_link: LICENSE
language:
  - en
  - ru
  - zh
tags:
  - traditional-chinese-medicine
  - acupuncture
  - 3d-simulation
  - lean4
  - formal-verification
  - hyperbolic-geometry
  - zero-gpu
---

**English** | [Русский](README.ru.md) | [简体中文](README.zh-CN.md)  
**Official Mirrors:** [GitHub (`pigeondoves`)](https://github.com/pigeondoves/thhf-phc-v1) · [Gitee (`dimpablo`)](https://gitee.com/dimpablo/thhf-phc-v1) · [Hugging Face (`dimpablo`)](https://huggingface.co/dimpablo/thhf-phc-v1)

> **Branch Navigation:** You are viewing **`main`** (Interactive 3D Acupuncture Simulator & Trilingual Web UI).  
> Looking for the lightweight headless CLI engine, C kernels, and Lean 4 formal proofs without 3D web assets? Switch to the **[`cli` branch](../../tree/cli)**.

# 岐伯 · THHF-PHC — Formal TCM Engine & Interactive 3D Acupuncture Simulator

**Qi Bo (岐伯) · THHF-PHC** is an interactive 3D acupuncture simulator and formally verified Traditional Chinese Medicine (TCM) diagnostic engine that runs entirely on CPU (**0 GPU**, **< 150 MB RAM**, **< 150 ms latency**).

Instead of wrapping a multi-gigabyte autoregressive LLM that hallucinates acupoints and ignores anatomical depth, THHF-PHC strips away transformer layers and replaces them with deterministic geometry, algebra, and formal proofs: a **16-dimensional Poincaré ball (\(\mathbb{B}^{16}\))**, **Min-Plus tropical semiring pruning**, **Port-Hamiltonian meridian dynamics**, **40 machine-checked Lean 4 theorems**, and a **Z-Anatomy 3D human body viewer**.

![3D Meridian Flows and Trilingual Interface](docs/screenshots/en/01_study_3d_flows.png)

---

## Table of Contents

1. [Why We Abandoned Transformers for Formal Geometry](#1-why-we-abandoned-transformers-for-formal-geometry)
2. [Quick Start in 30 Seconds](#2-quick-start-in-30-seconds)
3. [Training Modes: `Study` vs `Exam`](#3-training-modes-study-vs-exam)
4. [3D Needle Safety & De-Qi Probing (`SAT = 0`)](#4-3d-needle-safety--de-qi-probing-sat--0)
5. [Patient Records & Four Examinations (`Si Zhen · 四诊`)](#5-patient-records--four-examinations-si-zhen--四诊)
6. [Under the Hood: Five-Layer Fibration & Custom Binaries](#6-under-the-hood-five-layer-fibration--custom-binaries)
7. [Project Structure](#7-project-structure)

---

## 1. Why We Abandoned Transformers for Formal Geometry

Standard medical LLMs suffer from three structural flaws:
* **Probabilistic Hallucination:** Next-token prediction cannot mathematically guarantee that a chosen acupoint won't perforate bone or pleura, nor can it enforce classical *Suwen* / *Lingshu* contraindications.
* **2D Textbook Blindness:** Flat meridian charts hide how close a point sits to underlying skeletal structures and how subcutaneous adipose tissue (BMI–SAT) shifts fascial depth.
* **Heavy Hardware Footprint:** Running a 3D anatomical viewer alongside an LLM typically demands gigabytes of VRAM.

**How THHF-PHC solves this:**
* **Apophatic Pruning in Tropical Algebra:** Unsafe or clinically contradictory pathways are mapped to \(+\infty\) in the Min-Plus semiring \((\mathbb{N}_\infty, \min, +)\) and algebraically annihilated before a protocol is ever proposed.
* **Proof-Carrying Safety (`Lean 4`):** Core invariants—from distal needle depth clamping (`SafeDepthClamping.lean`) to terminal state vetoes (`AnamnesisFolder.lean`) and zero-hardcode audits (`BytecodeHardcodeAudit.lean`)—are formally verified in Lean 4.
* **Custom Ultra-Compact Binary Formats:** Distilled multilingual semantics, sparse Small-World connectomes, and tropical meridian tables live in three custom mmap-ready binary containers (`.phb`, `.cnb`, `.tcb`) totaling **under 10 MB**.

---

## 2. Quick Start in 30 Seconds

### Prerequisites
* **Python 3.10+** (standard library + NumPy + SQLite; **no PyTorch, CUDA, or llama.cpp required**)
* Any modern desktop browser (Firefox, Chrome, Edge) with WebGL enabled

### Install & Launch (`pip` + `qibo` CLI)
```bash
git clone https://github.com/pigeondoves/thhf-phc-v1.git
cd thhf-phc-v1
pip install -e .
qibo
```
*(Optional)* Recompile C kernels from `runtime_c/`, verify Lean 4 proofs, or run smoke tests via `make all` (`make build` / `make verify` / `make test`).

Open **`http://localhost:5174/`** in your browser.  
Use the floating language capsule (**`🌐 EN / RU / 中文`**) below the **岐伯 · THHF** logo to switch the UI, point nomenclature, and canonical treatise citations on the fly.

---

## 3. Training Modes: `Study` vs `Exam`

Open the **Settings** modal to switch between two clinical training modes:

* **Study Mode (`Study`):** Renders active meridian tubes, selectively isolates affected Zang-Fu organs, displays point markers, and animates four physiological substance flows (**Qi**, **Blood**, **Heat**, **Dampness**) along 3D splines. Both diagnostic and treatment canon references are visible.
* **Exam Mode (`Exam`):** Hides internal organ highlights, meridian overlays, and treatment protocol spoilers before you insert a needle. You must inspect the patient's symptoms, read the **Canonical Diagnostic Support** (*Suwen*, *Lingshu Jingmai*, *Yi'an*), locate the point by 3D anatomical landmarks, and test your needling depth.

![Exam Mode and Canonical Diagnostic Support](docs/screenshots/en/03_exam_canon_mode.png)

---

## 4. 3D Needle Safety & De-Qi Probing (`SAT = 0`)

Select any acupoint by WHO code or name (e.g., `ST36`, `LI4`, `LR3`, `CV21`) or click directly on the 3D body:

1. **Ray-Cast Bone Clearance:** The engine casts a ray from the skin surface into the 3D skeletal mesh (`bone.glb`) and reports exact distance to bone (`Bone: ... | Safe <= ... mm`).
2. **BMI–SAT Fascial Interface:** Computes effective fascial depth (`Zc013` interface depth theorem), enforcing zero adipose bloat on distal extremity ports (`SAT = 0` on fingers/toes).
3. **Formal Depth Clamping:** Exceeding the safe anatomical boundary triggers a formal Lean 4 invariant violation (`SafeDepthClamping`) and blocks unsafe insertion.

![De-Qi Probe and Bone Safety Distance](docs/screenshots/en/02_deqi_safety_probe.png)

---

## 5. Patient Records & Four Examinations (`Si Zhen · 四诊`)

Click **Records / Examination** to open the clinical case manager:
* **Four Examinations (`Si Zhen · 四诊`):** Log Inspection (tongue body & coating), Auscultation/Olfaction, Inquiry (chills/fever, sleep, appetite, pain), and Palpation (pulse qualities).
* **Longitudinal Memory (`Anamnesis/`):** Tracks patient trajectories over time with explicit `SUPERSEDES` edges when acute symptoms resolve, while preserving constitutional traits (high BMI, lateralization) and enforcing terminal safety locks.

![Patient Records and Four Examinations](docs/screenshots/en/04_anamnesis_sizhen.png)

---

## 6. Under the Hood: Five-Layer Fibration & Custom Binaries

Every query passes through a five-layer mathematical fibration \(\pi: E \to B\) compiled into zero-dependency C shared libraries (`runtime_c/`):

| Layer | Binary / Kernel | Mathematical Mechanism |
| :--- | :--- | :--- |
| **\(\varphi_0\) Knowledge Graph** | `tcm_graph.db` | SQLite FTS5 + 363 WHO acupoints, *Huangdi Neijing*, *Shanghan Lun*, and 1,257 structured *Yi'an* cases |
| **\(\varphi_1\) Hyperbolic Space** | `organism_v1.phb` (`libphb_runtime.so`) | 151,936 multilingual tokens (EN/RU/ZH) projected onto a 16D Poincaré ball \(\mathbb{B}^{16}\) with DEQ fixed-point solving |
| **\(\varphi_2\) Connectome** | `organism_v2.cnb` (`libcnb_runtime.so`) | Sparse CSR Small-World neural avalanche network (\(p^*=0.1614\), \(E/I=89.6\%\), cross-lateral \(L \leftrightarrow R\) transfer) |
| **\(\varphi_3\) Meridian Physics** | `organism_v3.tcb` (`libqi_sim.so`, `libtropical_forge.so`) | Port-Hamiltonian \((J - R)\) 48D tensor dynamics (\(12 \text{ channels} \times 4 \text{ substances}\)) + Min-Plus tropical chain solver |
| **\(\varphi_4\) Canon Narrator** | `python_api/logos_narrator.py` | Zero-hardcode synthesis grounded in *Ziwu Liuzhu* circadian watches and *Suwen* generation/control laws |

---

## 7. Project Structure

```text
thhf-phc-v1/
├── pyproject.toml          # Editable pip package manifest (`pip install -e .` -> `qibo`)
├── fusion_launcher.py      # Unified HTTP + API server (3D Web UI + C/Python TCM Core)
├── dist/                   # Ready-to-run production web bundle & Z-Anatomy 3D assets
├── docs/screenshots/       # Localized UI screenshots (en / ru / zh)
├── web/                    # 3D Z-Anatomy viewer source (TypeScript / Vite) & meridian splines
├── python_api/             # Five-layer fibration engine, hyperbolic router, i18n & anamnesis
├── runtime_c/              # Zero-dependency C kernels (Poincaré, PHB, CNB2, Qi-Sim, Tropical)
├── lean_core/              # Formal Lean 4 proofs of topological, routing & zero-hardcode invariants
├── lean_medical/           # Formal Lean 4 proofs of TCM classics, BMI-SAT & distal safety clamping
├── weights/                # Packed organism container (.thhf -> .phb / .cnb / .tcb / .db)
├── resources/              # Native localization string tables (en / ru / zh)
└── tests/                  # Smoke, i18n & AST/bytecode zero-hardcode verification tests
```

## Disclaimer & License

This software is a computational research and educational simulator for formal verification and Traditional Chinese Medicine modeling. It is not a certified medical device and must not be used for clinical diagnosis or treatment.

Released under the [MIT License](LICENSE).

## License & Contact

Licensed under **Business Source License 1.1 (`BUSL-1.1`)**, changing to **Apache-2.0** on `2030-12-27` (see `LICENSE`).
Contributing, collaboration, or commercial licensing:

- **Telegram:** [@pigeondoves](https://t.me/pigeondoves)
- **Email:** [dimpablo@yandex.ru](mailto:dimpablo@yandex.ru)
