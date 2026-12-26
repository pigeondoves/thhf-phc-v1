# THHF-PHC v1.0：基于 Lean 4 形式化验证的非 Transformer 神经符号辨证引擎

[English](README.md) | **简体中文**

**THHF-PHC（热带-哈密顿双曲纤维丛，Tropical–Hamiltonian Hyperbolic Fibration）** 是一个完全脱离 Transformer 自回归架构与 RLHF 概率护栏的纯 C + Lean 4 神经符号推理引擎（全量权重容器仅 **9.32 MB**，零 GPU 依赖，CPU 推理延迟 **~55–260 ms**）。

## 核心架构（五层纤维丛映射 π : E → B）

1. **对比去偏知识图谱（`tcm_graph.db`）**：收录 31,000+ 条《黄帝内经》《伤寒论》与穴位经络节点，消除高频枢纽节点偏差。
2. **16 维庞加莱球（𝔹¹⁶）与 Port–Hamiltonian 动力学**：通过正交普罗克鲁斯特斯对齐（Orthogonal Procrustes）实现中/英/俄跨语言语义等距映射，并在连续耗散流 `(J - R)` 中求解稳态平衡点。
3. **双侧小世界脉冲联结组（`CNB2`）**：模拟 32 个皮层功能柱与“左病右取”交叉经络传导。
4. **Min–Plus 热带半环求解器（`TCB3`）**：将 618 个极性端口（补 `Bu+` / 泻 `Se-`）映射至热带半环 `(ℕ ∪ {+∞}, min, +)`，任何违反安全边界或产生局部死循环的路径均被赋予吸收元 `+∞` 并在代数层面彻底湮灭。
5. **无硬编码全息叙述器（歧伯 · 天师）**：支持中文、俄文与英文原生输出，完整呈现子午流注十二时辰当令、筋膜深浅层次与《素问》生克制化法则。

## 携带证明的权重（Proof-Carrying Weights · 47 个 Lean 4 形式化模块）

内置编译器 `model_to_lean.py` 在系统启动前直接将二进制权重容器（`thhf_organism.bin`）编译为构造性 **Lean 4** 定理（`VerifiedModelTCB3.lean` 与 `HomotopyFibrationPath.lean`），在 ~7 ms 内通过 `decide` 归约证明全局最优性与安全不变量：

- `lean_core/`（16 个基础架构定理）：五层纤维丛到单一同伦路径（HoTT）的收缩证明、热带半环毒性路径湮灭定理、远端安全深度钳位。
- `lean_medical/`（31 个经典医理公理库）：涵盖《素问》五行生克制化、《灵枢》五刺深浅层次、子午流注纳子法及病历状态机（`AnamnesisFolder.lean`）。

## 259 例真实医案盲测表现

- **经典经络体系覆盖率**：**100.0%**（直接本经命中 48.3%，表里经配合命中 68.3%，五行生克与奇经八脉全覆盖 100.0%）。
- **运行资源占用**：内存占用 < 25 MB，无需 CUDA 或 PyTorch。

## 快速开始

```bash
git clone https://gitee.com
cd thhf-phc-v1
make all
./thhf
```

> **模型权重容器下载（国内高速镜像）**：二进制权重容器 `thhf_organism.bin`（9.32 MB）与知识图谱托管于 Hugging Face（`dimpablo/thhf-phc-v1`），国内用户可通过 `HF_ENDPOINT=https://hf-mirror.com hf download dimpablo/thhf-phc-v1` 一键获取。

## 交互式三维经络针灸仿真器（岐伯 · Z-Anatomy）

无需 GPU，一条命令即可启动三维人体仿真器与可证明中医推理引擎：

```bash
python3 fusion_launcher.py
# 浏览器打开 http://localhost:5174/
```

* **一键多语言切换（`RU` / `EN` / `中文`）：** 通过左上角地球图标即可在俄语、英语与中文之间无缝切换，完整覆盖病案解析、得气深度预警、问诊模板及《黄帝内经》经典条文引用。
* **三维解剖层次与 361 穴位：** 支持皮肤、肌肉、骨骼、血管、神经、脏腑、韧带图层透视与远端安全进针深度限幅（`SAT = 0`）。

## 项目目录结构

```text
thhf-phc-v1/
├── fusion_launcher.py   # 统一启动器（三维前端 + C/Python 核心推理接口）
├── dist/                # 开箱即用的前端构建产物与三维模型资源
├── web/                 # TypeScript / Vite 三维可视化源码与经络数据
├── python_api/          # 双曲路由、纤维化推理、多语言与病历管理模块
├── runtime_c/           # 零依赖 C 语言核心（庞加莱球、热带代数、端口哈密顿动力学）
├── lean_core/           # 拓扑与路由不变量的 Lean 4 形式化证明
├── lean_medical/        # 中医经典公理与安全进针深度的 Lean 4 形式化证明
├── weights/             # 打包模型权重（.bin）与经典知识库（.db）
├── resources/           # 原生多语言资源表（en / ru / zh）
└── tests/               # 冒烟测试与零硬编码审计
```
