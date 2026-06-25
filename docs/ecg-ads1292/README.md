# ECG 异常检测系统 — 设计文档集

用开源 ECG 数据训练神经网络，用 **ADS1292** 实测数据验证，对心电异常做检测、分类与预警。
本目录是完整设计蓝图（设计阶段，暂不含代码实现）。

---

## 阅读顺序

| # | 文档 | 内容 | 何时读 |
|---|---|---|---|
| 1 | [design.md](./design.md) | **总蓝图**：目标、硬件、架构、数据、泛化、路线图、合规 | 先读这份 |
| 2 | [collection-protocol.md](./collection-protocol.md) | ADS1292 采集协议：电极、设备配置、时长、标注标准 | 采集实测数据前 |
| 3 | [dataset-processing.md](./dataset-processing.md) | 开源数据集处理：格式、导联提取、标签统一映射 | 搭数据 pipeline 前 |
| 4 | [model-architecture.md](./model-architecture.md) | 模型结构：CNN+Transformer+DANN 层配置与损失 | 实现模型前 |
| 5 | [evaluation.md](./evaluation.md) | 评估：指标、留一数据集验证、ADS1292 验证、校准 | 设计实验前 |
| 6 | [deployment-inference.md](./deployment-inference.md) | 部署：数据通路、在线推理、预警引擎、服务工程 | 上线前 |
| 7 | [self-supervised-pretraining.md](./self-supervised-pretraining.md) | 自监督预训练（阶段 6 增益项） | 基线跑通后 |
| — | [decisions-and-risks.md](./decisions-and-risks.md) | 决策记录 + 风险与开放问题 | 随时查阅 |

---

## 一页速览

| 维度 | 定稿 |
|---|---|
| 硬件 | ADS1292，胸前 Mason-Likar，2 通道 ≈ Lead I + II，**500Hz** |
| 第一阶段目标 | 已发生异常的**多标签分类**：房颤/室早/房早/心动过速过缓/节律不齐 |
| 架构 | **云端**推理，**CNN + Transformer 混合**（+DANN 域对抗分支） |
| 数据 | **多源**：PTB-XL + MIT-BIH + CinC2017 + Chapman/Georgia/Ningbo |
| 泛化（一等公民） | 多源训练 + 留一数据集验证 + 生理化增强 + 域对抗 + 自监督 + 鲁棒归一化 |
| 输入 | `[2通道 × 5000点 @500Hz]`（10s 窗；房颤辅 30s 窗） |
| 成败点 | **ADS1292 实测验证 + 微调**（消除胸前形态域差异） |

---

## 核心理念

1. **泛化 > 模型规模**：在自己测试集上的高分不代表真实表现；以**跨域（L2/L3）**指标为准。
2. **域差异不可消除、只能压缩**：任何"零域差异"结论不可信；目标是把掉幅从灾难性压到可接受，剩余靠实测微调。
3. **预处理训练/推理逐位一致**：否则前面的泛化努力全废。
4. **医疗免责**：认证前输出仅为研究/参考，不作临床诊断依据。

---

## 当前状态

- ✅ 设计阶段：7 份设计文档 + 决策/风险文档，覆盖硬件→数据→模型→训练→评估→部署→进阶
- ⬜ 实现阶段：尚未开始（数据 pipeline / 模型 / 训练 / 评估 / 服务）
- ⬜ 数据采集：ADS1292 实测数据采集与标注尚未开始
