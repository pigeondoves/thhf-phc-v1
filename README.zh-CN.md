[English](README.md) | [Русский](README.ru.md) | **简体中文**  
**官方镜像仓库：** [GitHub (`pigeondoves`)](https://github.com/pigeondoves/thhf-phc-v1) · [Gitee (`dimpablo`)](https://gitee.com/dimpablo/thhf-phc-v1) · [Hugging Face (`dimpablo`)](https://huggingface.co/dimpablo/thhf-phc-v1)

> **分支导航：** 您当前查看的是 **`main`**（交互式三维针灸模拟器与三语 Web 界面）。  
> 如需不含三维 Web 资源的轻量级无头命令行引擎、C 语言内核及 Lean 4 形式化证明，请切换至 **[`cli` 分支](../../tree/cli)**。

# 岐伯 · THHF-PHC — 形式化中医推演引擎与交互式三维针灸模拟器

**岐伯（Qi Bo）· THHF-PHC** 是一款可完全在 CPU 上本地运行的交互式三维中医针灸模拟器与形式化验证辨证引擎（**0 GPU**、**内存占用 < 150 MB**、**响应延迟 < 150 ms**）。

不同于容易产生穴位幻觉且忽视解剖深度的数 GB 自回归大语言模型，THHF-PHC 彻底剥离了 Transformer 层，转而采用确定性的几何、代数与形式化证明架构：**16 维庞加莱球（\(\mathbb{B}^{16}\)）**、**Min-Plus 热带半环剪枝**、**端口-哈密顿（Port-Hamiltonian）经络动力学**、**40 条 Lean 4 机器验证定理**以及 **Z-Anatomy 三维人体解剖视图**。

![三维经络气血运行与三语界面](docs/screenshots/zh/01_study_3d_flows.png)

---

## 目录

1. [为何摒弃 Transformer 而转向形式化几何](#1-为何摒弃-transformer-而转向形式化几何)
2. [30 秒快速启动](#2-30-秒快速启动)
3. [训练模式：`学习（Study）` 与 `考核（Exam）`](#3-训练模式学习study-与-考核exam)
4. [三维进针安全与得气探测（`SAT = 0`）](#4-三维进针安全与得气探测sat--0)
5. [病历档案与中医四诊（`望闻问切 · 四诊`）](#5-病历档案与中医四诊望闻问切--四诊)
6. [底层架构：五层纤维丛映射与自定义二进制容器](#6-底层架构五层纤维丛映射与自定义二进制容器)
7. [项目结构](#7-项目结构)

---

## 1. 为何摒弃 Transformer 而转向形式化几何

传统医疗大语言模型存在三个结构性缺陷：
* **概率性幻觉：** 基于下一词元预测的生成机制无法从数学上保证所选穴位不会刺伤骨骼或胸膜，也无法严格执行《素问》《灵枢》的针刺禁忌。
* **二维图谱盲区：** 平面经络图难以直观呈现穴位与深层骨骼结构的空间距离，以及皮下脂肪厚度（BMI–SAT）对筋膜界面深度的影响。
* **高昂硬件门槛：** 同时运行三维解剖模型与大语言模型通常需要数 GB 显存。

**THHF-PHC 的解决方案：**
* **热带代数否定式剪枝：** 在 Min-Plus 半环 \((\mathbb{N}_\infty, \min, +)\) 中，不安全或违背医理的经络路径会被映射为 +∞，在生成方案前即从代数层面彻底剔除。
* **携带证明的安全性（`Lean 4`）：** 核心不变量——包括四肢末端穴位进针深度钳制（`SafeDepthClamping.lean`）、危重状态治疗熔断（`AnamnesisFolder.lean`）以及零硬编码 AST/字节码审计（`BytecodeHardcodeAudit.lean`）——均已通过 Lean 4 编译器形式化验证。
* **超紧凑二进制容器：** 蒸馏后的多语言语义、稀疏小世界连接组及热带经络表封装于三个支持 `mmap` 的自定义二进制文件（`.phb`、`.cnb`、`.tcb`）中，总大小**不足 10 MB**。

---

## 2. 30 秒快速启动

### 环境要求
* **Python 3.10+**（仅需标准库 + NumPy + SQLite；**无需 PyTorch、CUDA 或 llama.cpp**）
* 任意支持 WebGL 的现代桌面浏览器（Firefox、Chrome、Edge）

### 安装与启动（`pip` + `qibo` 命令）
```bash
git clone https://github.com/pigeondoves/thhf-phc-v1.git
cd thhf-phc-v1
pip install -e .
qibo
```
*（可选）* 如需从 `runtime_c/` 重新编译 C 语言内核、校验 Lean 4 定理或运行冒烟测试，可执行 `make all`（`make build` / `make verify` / `make test`）。

在浏览器中打开 **`http://localhost:5174/`**。  
点击 **岐伯 · THHF** 徽标下方的悬浮语言胶囊（**`🌐 EN / RU / 中文`**），即可实时切换界面语言、穴位命名体系及经典文献引文。

---

## 3. 训练模式：`学习（Study）` 与 `考核（Exam）`

打开 **设置** 面板，可在两种临床训练模式之间自由切换：

* **学习模式（`Study`）：** 显示激活经络管道、选择性高亮病变脏腑、标注穴位名称，并沿三维样条曲线动态演示 **气、血、热、湿** 四种生理病理流向；同时展示诊断与治法经典依据。
* **考核模式（`Exam`）：** 在进针前隐藏脏腑高亮、经络走形线及处方提示。学员需依据主诉症状与 **经典辨证依据**（《素问》《灵枢·经脉》《名医类案》），结合三维解剖标志自主定位穴位并验证安全进针深度。

![考核模式与经典辨证依据](docs/screenshots/zh/03_exam_canon_mode.png)

---

## 4. 三维进针安全与得气探测（`SAT = 0`）

通过 WHO 标准代码或中文穴名检索（例如 `ST36`、`LI4`、`LR3`、`CV21`），或直接在三维人体模型上点击选穴：

1. **骨面射线安全测距：** 引擎从皮肤表面向深层三维骨骼网格（`bone.glb`）发射射线，实时计算至骨面的精确距离（`骨距: ... | 安全 <= ... mm`）。
2. **BMI–SAT 筋膜界面深度：** 依据 `Zc013` 界面深度定理计算有效筋膜层深，并强制手足末端井荥穴（手指/足趾）脂肪修正量为零（`SAT = 0`）。
3. **形式化深度钳制：** 若设定深度超出解剖安全边界，将触发 Lean 4 形式化不变量告警（`SafeDepthClamping`）并阻止危险进针。

![得气探测与骨面安全距离监测](docs/screenshots/zh/02_deqi_safety_probe.png)

---

## 5. 病历档案与中医四诊（`望闻问切 · 四诊`）

点击 **病历 / 四诊** 打开临床病案管理器：
* **中医四诊录入（`望闻问切 · 四诊`）：** 支持记录望诊（舌质与舌苔）、闻诊（声息气味）、问诊（寒热、睡眠、纳谷、疼痛）及切诊（脉象特征）。
* **纵向病程记忆（`Anamnesis/`）：** 随时间追踪患者状态演变；当急性症状缓解时自动建立 `SUPERSEDES` 替代边，同时保留体质特征（高 BMI、左右偏侧性）及危重安全锁定机制。

![病历档案与中医四诊面板](docs/screenshots/zh/04_anamnesis_sizhen.png)

---

## 6. 底层架构：五层纤维丛映射与自定义二进制容器

每次辨证推演均通过零依赖 C 语言共享库（`runtime_c/`）执行五层数学纤维丛映射 π: E → B：

| 纤维层 | 二进制文件 / C 内核 | 数学与物理机制 |
| :--- | :--- | :--- |
| **φ₀ 知识图谱** | `tcm_graph.db` | SQLite FTS5 + 363 个 WHO 标准穴位、《黄帝内经》《伤寒论》及 1,257 例结构化医案 |
| **φ₁ 双曲空间** | `organism_v1.phb`（`libphb_runtime.so`） | 151,936 个多语言词元（英/俄/中）投影至 16 维庞加莱球 \(\mathbb{B}^{16}\)，结合 DEQ 深度平衡不动点求解 |
| **φ₂ 神经连接组** | `organism_v2.cnb`（`libcnb_runtime.so`） | 稀疏 CSR 小世界神经雪崩网络（\(p^*=0.1614\)，兴奋/抑制比 E/I=89.6%，左病右取交叉传导） |
| **φ₃ 经络动力学** | `organism_v3.tcb`（`libqi_sim.so`、`libtropical_forge.so`） | 端口-哈密顿 (J - R) 48 维张量动力学（12 经络 × 4 气血津液因子）+ Min-Plus 热带路径求解器 |
| **φ₄ 经典叙事器** | `python_api/logos_narrator.py` | 零硬编码临床推演生成，融合子午流注十二时辰开穴与《素问》生克制化法则 |

---

## 7. 项目结构

```text
thhf-phc-v1/
├── pyproject.toml          # pip 可编辑安装包配置（`pip install -e .` -> `qibo` 命令）
├── fusion_launcher.py      # 统一 HTTP + API 服务（三维 Web 界面 + C/Python 中医内核）
├── dist/                   # 预构建生产级前端资源与 Z-Anatomy 三维解剖资产
├── docs/screenshots/       # 多语言界面截图（en / ru / zh）
├── web/                    # 三维人体视图源码（TypeScript / Vite）与经络样条数据
├── python_api/             # 五层纤维丛引擎、双曲路由器、国际化与病历管理模块
├── runtime_c/              # 零依赖 C 语言内核（庞加莱球、PHB、CNB2、气血仿真、热带代数）
├── lean_core/              # 拓扑结构、路由稳定性与零硬编码不变量的 Lean 4 形式化证明
├── lean_medical/           # 中医经典法则、BMI-SAT 及末端穴位进针安全的 Lean 4 形式化证明
├── weights/                # 打包有机体容器（.thhf -> .phb / .cnb / .tcb / .db）
├── resources/              # 原生多语言本地化词表（en / ru / zh）
└── tests/                  # 冒烟测试、多语言校验及 AST/字节码零硬编码审计测试
```

## 免责声明与开源协议

本软件仅用于形式化验证与传统中医计算建模的科研及教学演示，不属于认证医疗器械，不可用于实际临床诊断或治疗。

本项目基于 [MIT 协议](LICENSE) 开源发布。
