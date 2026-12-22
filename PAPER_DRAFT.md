# Tropical–Hamiltonian Hyperbolic Fibration (THHF): A Proof-Carrying Non-Transformer Architecture with Constructive Lean 4 Verification

**Abstract**
Autoregressive Large Language Models (LLMs) suffer from quadratic attention complexity $O(N^2)$, stochastic hallucination, frequency-driven hub collapse (Maximum Likelihood Estimation bias), and the absence of hard formal safety guarantees. We introduce **Tropical–Hamiltonian Hyperbolic Fibration (THHF)**, a zero-transformer neuro-symbolic architecture formulated as a five-layer fiber bundle $\pi : E \to B$ over a query base space $B$. Instead of next-token autoregression, THHF routes semantic queries through: (1) a contrastively debiased knowledge graph ($\text{Db}$), (2) a 16-dimensional Poincaré ball $\mathbb{B}^{16}$ solved via damped Port–Hamiltonian Deep Equilibrium (DEQ) dynamics, (3) a sparse bilateral small-world spiking connectome ($\text{CNB2}$), (4) a deterministic Min–Plus tropical semiring solver ($\text{TCB3}$) that algebraically annihilates toxic or non-viable state transitions into $+\infty$, and (5) a causal catamorphic narrator ($\text{Logos}$). Crucially, THHF implements **Proof-Carrying Weights**: a compiler (`model_to_lean`) extracts quantized binary transitions into constructive `Nat` structures verified by **Lean 4** (`decide` / `omega`) prior to execution. Evaluated on 259 real-world clinical cases from classical Traditional Chinese Medicine (TCM), THHF achieves **100.0% canonical meridian-system coverage** (48.3% direct, 68.3% *Biao–Li* coupled, 100.0% full *Wu–Xing* / Extraordinary Vessels) with an end-to-end CPU inference latency of **~55–160 ms**, zero GPU requirement, and a **< 10 MB** total footprint.

---

## 1. Introduction: Escaping the Autoregressive Paradigm
Modern foundation models rely almost exclusively on dense transformer blocks trained via cross-entropy over token sequences. While effective for open-ended text generation, this paradigm exhibits fundamental structural flaws when applied to high-stakes control, physiological modeling, and formal reasoning:

1. **Hub Collapse (MLE Frequency Bias):** Standard cross-entropy rewards high-frequency tokens and generic clinical hubs, drowning out rare, high-specificity diagnostic nodes (`AntiHubRudiment.lean`).
2. **Soft Probabilistic Guardrails:** Safety constraints in LLMs rely on post-hoc alignment (RLHF), offering no mathematical guarantee against generating contraindicated or lethal action sequences.
3. **Opaque State Transitions:** Text generation conflates internal state dynamics with surface linguistic phrasing, making causal traceability impossible.

We propose **THHF**, a Control-Theoretic AI architecture that decouples *state inference* from *linguistic projection*. Language is treated strictly as a deterministic catamorphic telemetry readout of a converged dynamical system, backed by constructive machine-checked proofs in **Lean 4**.

---

## 2. Mathematical Architecture: The Five-Layer Fibration $\pi : E \to B$
Let $B$ denote the base space of user queries, equipped with domain projection and language detection predicates. Over each base point $b \in B$, we construct a total space $E_b$ decomposing into five coupled fibers (`UnifiedFibration.lean`):

$$E_b = \text{Db}_b \times \text{Ball}_b \times \text{Connectome}_b \times \text{Qi}_b \times \text{Speech}_b$$

A global section $\sigma : B \to E$ maps an input query through five sequential morphisms executed in native C kernels (`libpoincare.so`, `libphb_runtime.so`, `libcnb_runtime.so`, `libqi_sim.so`, `libtropical_forge.so`):

### 2.1 Layer $\phi_0$: Contrastively Debiased Knowledge Fiber ($\text{Db}_b$)
To eliminate hub dominance, raw retrieval scores from an indexed knowledge base (`tcm_graph.db`, 31,666+ records) are normalized by inverse node propensity (InfoNCE debiasing). As proven in `AntiHubRudiment.lean`, for a frequent hub $h$ and a specific diagnostic node $d$:

$$3 \cdot \text{Score}_{\text{debiased}}(h) < \text{Score}_{\text{debiased}}(d)$$

guaranteeing that specific pathology overrides generic memory attractors.

### 2.2 Layer $\phi_1$: Hyperbolic Poincaré Ball & Port–Hamiltonian DEQ ($\text{Ball}_b$)
Lexical tokens (151,936 vocabulary aligned via Orthogonal Procrustes, `ZeroHardcodeIsometry.lean`) and graph nodes are embedded in the 16-dimensional open Poincaré ball $\mathbb{B}^{16} = \{z \in \mathbb{R}^{16} : \|z\| < 1\}$ with Riemannian metric:

$$d_{\mathbb{B}}(u, v) = \operatorname{arccosh}\left(1 + \frac{2\|u - v\|^2}{(1 - \|u\|^2)(1 - \|v\|^2)}\right)$$

Rather than fixed-depth layers, $\phi_1$ solves for an equilibrium attractor $z^* \in \mathbb{B}^{16}$ in the tangent space $\log_0(z)$ under a Port–Hamiltonian flow $(J - R)$, where $J = \frac{1}{2}(A - A^\top)$ governs energy-conserving circulation and $R \succeq 0$ governs dissipation (`DiscreteToContinuous.lean`, `HyperbolicAutoSchema.lean`).

### 2.3 Layer $\phi_2$: Bilateral Small-World Spiking Connectome ($\text{Connectome}_b$)
The converged hyperbolic state seeds a sparse Compressed Sparse Row (CSR) spiking network (`organism_v2.cnb`) organized into 32 cortical-like hyperbolic columns (`TopologyV2.lean`, `AvalancheContract.lean`). Lateral routing implements contralateral cross-meridian conduction (*Zuo Bing You Qu*), propagating left-sided lesions to right-sided regulatory pathways and vice versa.

### 2.4 Layer $\phi_3$: Tropical Min–Plus Semiring Solver ($\text{Qi}_b$)
Continuous physiological state is represented as a 48-dimensional tensor $S \in \mathbb{R}^{12 \times 4}$ across 12 meridians and 4 state axes (*Qi*, *Blood*, *Heat*, *Dampness*), governed by a continuous-time Port–Hamiltonian ODE (`libqi_sim.so`) calibrated with Elastic Weight Consolidation (EWC).

Action selection is formulated over the **Tropical Min–Plus Semiring** $\mathbb{T} = (\mathbb{N} \cup \{+\infty\}, \oplus, \otimes)$ where $a \oplus b = \min(a, b)$ and $a \otimes b = a + b$ (`TropicalSelection.lean`):

* Each anatomical acupoint $i \in \{1, \dots, 309\}$ splits into two polar states: **Tonification** ($2i$, `Bu+`) and **Drainage** ($2i+1$, `Se-`), yielding 618 polar ports (`organism_v3.tcb`).
* During offline deterministic forging (`libtropical_forge.so`), 190,000+ candidate transitions are simulated against $S_0$. Any transition that triggers lethal depletion, violates anatomical depth ceilings, or forms a refractory 2-cycle ($ch_1 = ch_2 \land pol_1 \neq pol_2$) is assigned weight $+\infty$.
* By the tropical annihilation theorem (`lethal_edge_annihilates_chain`), any path containing a $+\infty$ edge evaluates to $+\infty$ and is algebraically excluded from $\arg\min$.

### 2.5 Layer $\phi_4$: Causal Catamorphic Narrator ($\text{Speech}_b$)
Instead of stochastic token sampling, $\phi_4$ acts as a structural catamorphism (`CausalLogos.lean`, `SpeechRefinement.lean`) projecting the converged state shift $\Delta S = S_{\text{out}} - S_0$, fascial interface depths, circadian windows (*Zi–Wu Liu–Zhu*), and tropical port chain into localized output (`en.lproj`, `ru.lproj`, `zh.lproj`) without hardcoded domain dictionaries.

---

## 3. Proof-Carrying Weights and Lean 4 Verification
A core contribution of THHF is **automated weight certification**. The compiler `model_to_lean.py` reads the binary artifact `organism_v3.tcb`, quantizes surviving edge weights into constructive natural numbers (`Nat` milli-units), and emits `VerifiedModelTCB3.lean`.

The Lean 4 kernel (`thhf_lean_lib/`, 15 foundational architecture modules + 31 domain canon modules in `medical_tcm_lean/`) verifies key invariants via constructive reduction (`decide` and `omega`) in milliseconds:

1. **Finite Global Extremum (`model_extremum_is_finite_and_exact`):** Proves that inductive Min–Plus folding over the extracted weight matrix yields an exact finite minimum (`TropNat.val 279`).
2. **Algebraic Safety Barrier (`tropical_annihilates_lethal_choice`):** Proves that $+\infty$ acts as an absorbing zero under tropical multiplication, making unsafe transitions unreachable.
3. **Interior Connection Optimum (`FibrationOptimum.lean`):** Proves that layer coupling weights $(\alpha_{\text{db}}, \alpha_{\text{cnb}}, \alpha_{\text{qi}})$ achieve a strict interior maximum over degenerate boundary regimes.
4. **Longitudinal Memory & Terminal Veto (`AnamnesisFolder.lean`):** Formalizes patient state cards (`Anamnesis/<id>.md`) with explicit `SUPERSEDES` symptom invalidation and a hard symbolic veto (`guofied_card_blocks_treatment`) blocking intervention when vitality reaches zero.

---

## 4. Experimental Evaluation
We evaluated THHF-PHC-v1 on a blind benchmark of **259 real-world clinical case records** from the Ni Haixia archive, hiding ground-truth acupoint prescriptions and comparing THHF's 3-step tropical chain against practitioner selections:

| Evaluation Metric | Result (259 Cases) | Architectural Mechanism |
| :--- | :--- | :--- |
| **Direct Meridian Hit Rate** | **48.3%** (125 / 259) | Exact match on primary affected meridian |
| **Exterior–Interior (*Biao–Li*) Hit Rate** | **68.3%** (177 / 259) | Contralateral & coupled channel involution |
| **Full Canonical Graph Coverage** | **100.0%** (259 / 259) | *Wu–Xing* generation/control cycles & Extraordinary Vessels |
| **Mean CPU Inference Latency** | **~55–160 ms** | Native C kernels (`-O2`), 0 GPU, < 25 MB RAM |
| **Total Release Footprint** | **9.6 MB** | Binary weights (`.phb`, `.cnb`, `.tcb`) + 46 Lean 4 proofs |

### Key Ablation Findings
* **EWC & Mutant Regularization:** Unregularized synthetic augmentation drove damping parameters into saturation ($\beta_{\text{damp}} = 1.800$, calibration Loss = 3312.7). Enforcing subordinate mutant weights ($w_{\text{mut}} = 0.25 < w_{\text{real}} = 1.0$) and interior clamping ($\beta_{\text{damp}} = 1.305$) reduced calibration loss by **20×** (to `163.12`) and increased surviving tropical edges from 58 to 284.
* **Zero-Hardcode Geometric Projection:** Replacing manual keyword dictionaries with geodesic attraction $d_{\mathbb{B}}(u, v_{\text{pole}})$ in $\mathbb{B}^{16}$ enabled cross-lingual resolution (English, Russian, Mandarin) and metaphorical symptom recognition without hardcoded string lists.

---

## 5. Conclusion
THHF demonstrates that specialized domain reasoning, continuous physiological simulation, and verifiable safety guarantees do not require multi-billion-parameter transformers. By uniting hyperbolic embeddings, Port–Hamiltonian dynamics, tropical algebra, and constructive Lean 4 proofs, THHF provides a fast, transparent, and mathematically certified blueprint for Proof-Carrying AI.
