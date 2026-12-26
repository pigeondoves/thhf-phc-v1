[English](README.md) | [Русский](README.ru.md) | **简体中文**

> **分支导航：** 您当前查看的是 **`cli`** 分支（轻量级无头命令行引擎、零依赖 C 语言内核及 Lean 4 形式化证明，**体积 < 10 MB**）。  
> 如需**交互式三维针灸模拟器、气血热湿四流可视化与三语 Web 界面**，请切换至 **[`main` 主分支](../../tree/main)**。

# THHF-PHC-v1 — 形式化中医推演引擎（`cli` 轻量命令行版）

**THHF-PHC-v1（Tropical-Hamiltonian Hyperbolic Fibration — Proof-Carrying）** 是一款完全摒弃 Transformer 架构的确定性中医辨证与临床推演引擎。`cli` 分支专为无头服务器、嵌入式环境及形式化验证流水线设计，剥离了所有 Z-Anatomy 三维网格与浏览器前端资源，可直接在终端高效运行（**0 GPU**、**内存占用 < 80 MB**、**响应延迟 < 50 ms**）。

## 1. 为何设立独立的 `cli` 无头分支？

* **极致轻量（< 10 MB）：** 去除 Z-Anatomy 三维模型与前端构建产物后，整个运行环境仅包含三个支持 `mmap` 的二进制容器（`.phb`、`.cnb`、`.tcb`）及索引化 SQLite 知识库（`tcm_graph.db`）。
* **零概率幻觉：** 不同于自回归大语言模型，所有穴位筛选与经络路径均经过 Min-Plus 热带半环 \((\mathbb{N}_\infty, \min, +)\) 代数剪枝，并受 Lean 4 机器验证定理严格约束。
* **纵向病历记忆（`Anamnesis/<id>.md`）：** 支持多轮诊疗状态演化、症状更替边（`SUPERSEDES`）及危重终端状态形式化熔断（`AnamnesisFolder.lean`）。

## 2. 快速启动与命令行用法

### 环境要求
* **GCC / Clang** 与 **Make**
* **Python 3.10+**（标准库 + NumPy + SQLite；**无需 PyTorch、CUDA 或 llama.cpp**）

### 编译与运行
```bash
git clone -b cli https://github.com
cd thhf-phc-v1
make
./thhf "肝气郁结，胁肋胀痛，脉弦"
./thhf --train-mutants
python3 -m unittest discover -s tests
```

## 3. 五层数学纤维丛映射（`π: E → B`）

| 纤维层 | 二进制文件 / C 内核 | 数学与物理机制 |
| :--- | :--- | :--- |
| **φ₀ 知识图谱** | `tcm_graph.db` | SQLite FTS5 + 363 个 WHO 标准穴位、《黄帝内经》（《素问》《灵枢》）、《伤寒论》及 1,257 例结构化医案 |
| **φ₁ 双曲空间** | `organism_v1.phb`（`libphb_runtime.so`） | 151,936 个多语言词元（英/俄/中）嵌入 16 维庞加莱球 \(\mathbb{B}^{16}\)，经普罗克汝斯忒斯正交对齐与 DEQ 不动点求解 |
| **φ₂ 神经连接组** | `organism_v2.cnb`（`libcnb_runtime.so`） | 稀疏 CSR 小世界神经雪崩网络（\(p^* = 0.1614\)，兴奋/抑制比 E/I = 89.56%，左病右取交叉传导 `0.6147`，`deep_yin_gate = 0.7263`） |
| **φ₃ 经络动力学** | `organism_v3.tcb`（`libqi_sim.so`、`libtropical_forge.so`） | 端口-哈密顿 (J - R) 48 维张量动力学（12 经络 × 4 气血热湿因子）+ Min-Plus 热带求解器 + *Zc013* 筋膜层深 |
| **φ₄ 经典叙事器** | `python_api/logos_narrator.py` | 零硬编码临床推演生成，融合子午流注十二时辰开穴与《素问》生克制化法则 |

## 4. Lean 4 形式化验证（`40+ 条机器验证定理`）

* **`lean_core/`：** 证明双曲路由压缩映射、残差正交分解（`ResidualDiscovery.lean`）及字节码零硬编码合规性（`BytecodeHardcodeAudit.lean`）。
* **`lean_medical/`：** 证明四肢末端穴位进针深度钳制（`SafeDepthClamping.lean`）、BMI–SAT 筋膜界面深度边界（`InterfaceDepth.lean`）及危重临床状态熔断（`AnamnesisFolder.lean`）。

## 5. 项目结构

```text
thhf-phc-v1/ (cli 分支)
├── thhf                    # 命令行主入口与交互式 REPL
├── Makefile                # 原生 C 语言内核构建规则
├── python_api/             # 五层纤维丛引擎、双曲路由器与病历管理模块
├── runtime_c/              # 零依赖 C 语言内核（庞加莱球、PHB、CNB2、气血仿真、热带代数）
├── lean_core/              # 拓扑结构、路由稳定性与零硬编码不变量的 Lean 4 形式化证明
├── lean_medical/           # 中医经典法则、BMI-SAT 及末端穴位进针安全的 Lean 4 形式化证明
├── weights/                # 打包有机体容器（.thhf -> .phb / .cnb / .tcb / .db）
├── resources/              # 原生多语言本地化词表（en / ru / zh）
└── tests/                  # 单元测试、多语言校验及零硬编码审计测试
```

## 免责声明与开源协议

本软件仅用于形式化验证与传统中医计算建模的科研用途，不属于认证医疗器械。基于 [MIT 协议](LICENSE) 开源发布。
